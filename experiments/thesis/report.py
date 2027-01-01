"""Build thesis tables and figures from one explicit fresh run, without mining.

Example: python3 -m experiments.thesis.report --run-dir runs/thesis-20261119-fresh
Only the named run and its hash-identified real-data metadata are read. This
module deliberately does not import the current experiment configuration.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import pickle
import re
import shutil
import statistics
import subprocess
import time


from experiments.common import digest, write_json
# Preserve the report module's public imports for existing callers.
from experiments.thesis.report_tables import (
    DISPLAY_METHODS, counts, latex_tables, longtable, mean_sd, number,
    real_result_text, short_params, tex,
)
from experiments.thesis.report_figures import make_figures, project_rows

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("Naive", "Stride-only", "Pruning-only", "Full")
SHAPES = ("rectangle", "moving", "intermittent", "expanding")
FAILURE_STATUSES = ("timeout", "memory_limit", "unavailable", "error", "invalid_output")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data):
    write_json(path, data, trailing_newline=True)


def stats(values):
    values = [value for value in values if isinstance(value, (int, float))
              and not isinstance(value, bool) and math.isfinite(value)]
    return dict(n=len(values), mean=statistics.mean(values) if values else None,
                median=statistics.median(values) if values else None,
                std=statistics.stdev(values) if len(values) > 1 else None,
                min=min(values) if values else None, max=max(values) if values else None)


def same_value(rows, key):
    values = [row[key] for row in rows if key in row]
    return dict(value=values[0] if values and all(value == values[0] for value in values) else None,
                consistent=bool(values) and all(value == values[0] for value in values), values=values)


def is_repeat(row):
    return re.search(r"/repeat\d+$", row["key"]) is not None


def timing(rows, expected):
    measured = [row for row in rows if is_repeat(row)]
    successful = [row for row in measured if row.get("status") == "ok"]
    warmups = [row for row in rows if row["key"].rsplit("/", 1)[-1].startswith("warmup")]
    failures = [row for row in measured + warmups if row.get("status") != "ok"]
    seconds = [row.get("algorithm_seconds", row.get("elapsed_ms", 0) / 1000
                       if "elapsed_ms" in row else None) for row in successful]
    observed_statuses = Counter(row.get("status", "unknown") for row in measured)
    if len(successful) == expected and not failures:
        status = "ok"
    elif failures:
        status = "partial" if successful else failures[0].get("status", "error")
    else:
        status = "incomplete" if successful or warmups else "not_run"
    return dict(status=status, successful_repeats=len(successful), expected_repeats=expected,
                attempted_repeats=len(measured), statuses=dict(observed_statuses),
                warmup_statuses=dict(Counter(row.get("status", "unknown") for row in warmups)),
                algorithm_seconds=stats(seconds),
                peak_rss_bytes=stats(row.get("peak_rss_bytes") for row in successful),
                sampled_peak_tree_rss_bytes=stats(row.get("sampled_peak_tree_rss_bytes") for row in successful),
                wall_seconds=stats(row.get("wall_seconds") for row in successful),
                exact_match=dict(checked=sum(row.get("exact_match") is not None for row in successful),
                                 matched=sum(row.get("exact_match") is True for row in successful),
                                 mismatched=sum(row.get("exact_match") is False for row in successful)),
                intervals=same_value(successful, "intervals"),
                patterns=same_value(successful, "patterns"),
                transactions=same_value(successful, "transactions"),
                max_buffered_transactions=stats(row.get("max_buffered_transactions") for row in successful),
                max_open_components=stats(row.get("max_open_components") for row in successful),
                trial_keys=[row["key"] for row in rows],
                failures=[dict(key=row["key"], status=row.get("status"),
                               wall_seconds=row.get("wall_seconds"),
                               timeout_seconds=row.get("timeout_seconds"),
                               memory_limit_bytes=row.get("memory_limit_bytes"),
                               sampled_peak_tree_rss_bytes=row.get("sampled_peak_tree_rss_bytes"),
                               original_timeout_seconds=row.get("original_timeout_seconds"),
                               timeout_policy_changed_during_trial=row.get("timeout_policy_changed_during_trial", False),
                               error_tail=row.get("error_tail") or row.get("reason")) for row in failures])


class Run:
    def __init__(self, directory, metadata_path=None):
        self.directory = Path(directory).resolve()
        self.sources = {}
        self.config = self.read(self.directory / "config.json")
        self.records = self.read(self.directory / "records.json")
        self.by_key = {row["key"]: row for row in self.records}
        if len(self.by_key) != len(self.records):
            raise ValueError("records.json contains duplicate trial keys")
        self.expected_repeats = self.config["repeats"]
        if self.expected_repeats < 1:
            raise ValueError("repeats must be positive")
        environment = self.directory / "environment.json"
        self.environment = self.read(environment) if environment.exists() else {}
        policy = self.directory / 'resource_policy_changes.json'
        self.resource_policy_changes = self.read(policy) if policy.exists() else []
        local_metadata = self.directory / "metadata.json"
        self.metadata_path = Path(metadata_path).resolve() if metadata_path else (
            local_metadata if local_metadata.exists() else ROOT / "experiments/reports/thesis_metadata.json")
        self.metadata = self.read(self.metadata_path)
        self.best = {}
        for path in sorted(self.directory.glob("A*_best.json")):
            self.best[path.name.removesuffix("_best.json")] = self.read(path)
        self.stage_directories = {stage: str(self.directory) for stage in "ABCDE"}
        self.real_followup = None

    def replace_real_trials(self, directory):
        """Use an explicitly named E rerun without changing archived records.

        All E trials are replaced together; successful old trials are never
        selected to fill failures in the rerun. Inputs, mining parameters,
        timing conventions, repeats, hardware and the MD binary must agree.
        Resource limits may differ and are retained in real_followup.
        """
        other = Run(directory)
        if other.directory == self.directory:
            raise ValueError("real rerun must use a separate directory")
        if self.metadata != other.metadata:
            raise ValueError("real rerun metadata differs from the original inputs")
        for key in ("repeats", "warmups", "threads", "window_units", "pattern_length_limit", "batch_time", "rss"):
            if key not in self.config or self.config[key] != other.config.get(key):
                raise ValueError(f"real rerun changed measurement configuration: {key}")
        binaries = ("apriori_window/target/release/thesis_worker",
                    "apriori_window_md/target/release/thesis_worker")
        binary = next((name for name in binaries
                       if name in self.environment.get("binary_sha256", {})), binaries[0])
        expected = self.environment.get("binary_sha256", {}).get(binary)
        if not expected or other.environment.get("binary_sha256", {}).get(binary) != expected:
            raise ValueError("real rerun must use the same measured MD binary")
        for key in ("platform", "hardware", "rust"):
            if self.environment.get(key) != other.environment.get(key):
                raise ValueError(f"real rerun changed execution environment: {key}")
        fields = ("input_sha256", "spans", "threshold", "mode", "delta")
        for dataset in self.metadata["datasets"]:
            prefix = "E_" + dataset["id"]
            previous = self.rows(prefix)
            current = other.rows(prefix)
            if not previous or not current:
                raise ValueError(f"real rerun has no recorded trial for {prefix}")
            job = previous[0]["job"]
            for row in current:
                if any(row.get("job", {}).get(key) != job.get(key) for key in fields):
                    raise ValueError(f"real rerun changed mining inputs or parameters: {prefix}")
        if any(not row["key"].startswith("E_") for row in other.records):
            raise ValueError("real rerun directory must contain only experiment E")
        self.records = [row for row in self.records if not row["key"].startswith("E_")] + [
            dict(row, source_run_dir=str(other.directory)) for row in other.records]
        self.by_key = {row["key"]: row for row in self.records}
        self.sources.update(other.sources)
        self.stage_directories["E"] = str(other.directory)
        self.real_followup = dict(run_dir=str(other.directory), config=other.config,
                                  resource_policy_changes=other.resource_policy_changes,
                                  replaced_run_dir=str(self.directory))

    def read(self, path):
        # Hash exactly the bytes parsed, even if an active run replaces its
        # records file between this read and the end of report generation.
        raw = Path(path).read_bytes()
        self.sources[str(path)] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)

    def rows(self, prefix):
        return [row for row in self.records if row["key"].startswith(prefix + "/")]

    def timed(self, prefix):
        result = timing(self.rows(prefix), self.expected_repeats)
        generation = self.by_key.get(prefix + "/generation")
        result["generation_status"] = generation.get("status") if generation else None
        if generation and generation.get("status") != "ok":
            result["status"] = "generation_" + generation.get("status", "error")
        return result


def summarize_accuracy(run):
    expected_cases = [case for seed in run.config["seeds"] for case in
                      [f"A1_seed{seed}", *(f"A2_{shape}_seed{seed}" for shape in SHAPES)]]
    observed = {row["key"].split("/")[0] for row in run.records if row["key"].startswith(("A1_", "A2_"))}
    cases, groups = [], defaultdict(list)
    for case_id in dict.fromkeys(expected_cases + sorted(observed)):
        family, seed = case_id.rsplit("_seed", 1)
        reference = run.by_key.get(case_id + "/reference", {})
        histogram = multi_item_count = None
        if reference.get("status") == "ok":
            path = Path(reference["job"]["output"])
            raw = path.read_bytes()
            run.sources[str(path)] = hashlib.sha256(raw).hexdigest()
            truth = pickle.loads(raw)
            histogram = dict(sorted(Counter(len(pattern) for pattern in truth["regions"]).items()))
            if sum(histogram.values()) != reference["patterns"]:
                raise ValueError(f"{case_id}: GT pattern count differs from reference output")
            multi_item_count = sum(count for length, count in histogram.items() if length >= 2)
            del raw, truth
        case = dict(id=case_id, family=family, seed=int(seed),
                    generation_status=run.by_key.get(case_id + "/generation", {}).get("status", "not_run"),
                    reference_status=reference.get("status", "not_run"),
                    truth_patterns=reference.get("patterns"), truth_intervals=reference.get("intervals"),
                    truth_pattern_length_histogram=histogram, truth_multi_item_patterns=multi_item_count,
                    proposed=run.timed(case_id + "/proposed"), methods={})
        grid = run.config["grids_1d" if family == "A1" else "grids_md"]
        for method, parameters in grid.items():
            records = [row for row in run.rows(case_id + "/" + method) if "/grid" in row["key"]]
            final = run.best.get(case_id, {}).get(method)
            if final and final.get("declared", len(parameters)) != len(parameters):
                raise ValueError(f"{case_id}/{method}: declared parameter count changed")
            counts = Counter(row.get("status", "unknown") for row in records)
            successful = [row for row in records if row.get("status") == "ok"]
            item = dict(method=method, declared_parameters=len(parameters),
                        completed_parameters=len(successful), recorded_parameters=len(records),
                        attempted_parameters=final.get("attempted", len(records)) if final else
                        sum("reason" not in row for row in records),
                        missing_parameters=max(0, len(parameters) - len(records)),
                        statuses=dict(counts), selection_finalized=final is not None,
                        pattern_evaluation="not_applicable_known_pattern_input" if method in ("LISA", "ST-DBSCAN") else "native_patterns",
                        trials=[dict(key=row["key"], status=row.get("status"),
                                     params=row.get("job", {}).get("params"),
                                     pattern=row.get("pattern"), region=row.get("region"),
                                     algorithm_seconds=row.get("algorithm_seconds"),
                                     reason=row.get("reason", row.get("error_tail"))) for row in records])
            for task, metric in (("pattern", "f1"), ("region", "mean_jaccard")):
                candidate = final.get(task) if final else None
                if candidate is not None:
                    selected = run.by_key.get(candidate["key"])
                    if selected is None or selected.get("status") != "ok":
                        raise ValueError(f"{case_id}/{method}: selected trial is not successful")
                    if selected.get(task, {}).get(metric) != candidate.get(metric):
                        raise ValueError(f"{case_id}/{method}: selected score differs from records")
                    if selected.get("job", {}).get("params") != candidate.get("params"):
                        raise ValueError(f"{case_id}/{method}: selected parameters differ from records")
                    eligible = sorted((row for row in successful if row.get(task, {}).get(metric) is not None),
                                      key=lambda row: row["key"])
                    if eligible and candidate["key"] != max(eligible, key=lambda row: row[task][metric])["key"]:
                        raise ValueError(f"{case_id}/{method}: selected trial violates maximum/tie rule")
                    if task == "pattern":
                        actual = selected.get("pattern", {})
                        for name in ("precision", "recall"):
                            if name in candidate and candidate[name] != actual.get(name):
                                raise ValueError(f"{case_id}/{method}: selected {name} differs from records")
                        # Read both metrics from the F1 winner itself. Older
                        # records containing F1 alone retain undefined P/R.
                        candidate = dict(candidate, precision=actual.get("precision"), recall=actual.get("recall"))
                item[task] = candidate
            case["methods"][method] = item
            groups[(family, method)].append((case, item))
        cases.append(case)
    aggregates = []
    for (family, method), members in groups.items():
        counts = Counter()
        for _, item in members:
            counts.update(item["statuses"])
        aggregates.append(dict(family=family, method=method, expected_conditions=len(members),
                               successful_reference_conditions=sum(case["reference_status"] == "ok" for case, _ in members),
                               empty_truth_conditions=sum(case["truth_patterns"] == 0 for case, _ in members),
                               finalized_conditions=sum(item["selection_finalized"] for _, item in members),
                               declared_parameters=sum(item["declared_parameters"] for _, item in members),
                               completed_parameters=sum(item["completed_parameters"] for _, item in members),
                               missing_parameters=sum(item["missing_parameters"] for _, item in members),
                               statuses=dict(counts),
                               pattern_f1=stats(item["pattern"].get("f1") for _, item in members if item["pattern"]),
                               pattern_precision=stats(item["pattern"].get("precision") for _, item in members if item["pattern"]),
                               pattern_recall=stats(item["pattern"].get("recall") for _, item in members if item["pattern"]),
                               region_jaccard=stats(item["region"].get("mean_jaccard") for _, item in members if item["region"])))
    return dict(cases=cases, aggregates=aggregates,
                selection_rule="Each seed separately: maximum pattern F1 and maximum mean region Jaccard; ties retain declared grid order. Means exclude undefined/unavailable conditions.",
                precision_recall_rule="Precision and recall are taken from the same F1-selected trial, never optimized separately.",
                selection_scope="Best reconstruction on the evaluated ground truth, not generalization to unseen data.")


def summarize_performance(run):
    cases = [f"B_dimension{d}" for d in (1, 2, 3)]
    cases += [f"B_time{n}" for n in (100, 1000, 10000, 100000)]
    cases += [f"B_space{n}" for n in (10, 100, 1000, 10000)]
    cases += [f"B_items{n}" for n in (20, 40, 60, 80)]
    cases += sorted({row["key"].split("/")[0] for row in run.records if row["key"].startswith("B_")})
    return [dict(id=case, **run.timed(case)) for case in dict.fromkeys(cases)]


def summarize_ablation(run):
    rows = []
    for variant in VARIANTS:
        for trial in run.rows(f"C/{variant}"):
            timed = is_repeat(trial) or trial["key"].rsplit("/", 1)[-1].startswith("warmup")
            if timed and trial.get("status") == "ok" and trial.get("window_evaluations") is not None:
                raise ValueError(f"{trial['key']}: timing trial has window-metrics enabled")
        counter = run.by_key.get(f"C/{variant}/counter", {})
        count = counter.get("window_evaluations")
        if counter.get("status") == "ok" and (not isinstance(count, int) or isinstance(count, bool) or count < 0):
            raise ValueError(f"C/{variant}/counter: expected a nonnegative integer window count")
        rows.append(dict(id=variant, **run.timed(f"C/{variant}"),
                         counter=dict(status=counter.get("status", "not_run"),
                                      window_evaluations=counter.get("window_evaluations"),
                                      exact_match=counter.get("exact_match"),
                                      key=f"C/{variant}/counter")))
    naive_time = rows[0]["algorithm_seconds"]["mean"]
    naive_count = rows[0]["counter"]["window_evaluations"] if rows[0]["counter"]["status"] == "ok" else None
    for row in rows:
        seconds = row["algorithm_seconds"]["mean"]
        count = row["counter"]["window_evaluations"] if row["counter"]["status"] == "ok" else None
        row["speedup_vs_naive"] = naive_time / seconds if naive_time is not None and seconds else None
        row["evaluation_reduction_fraction"] = 1 - count / naive_count if naive_count and count is not None else None
    return rows


def summarize_streaming(run):
    groups = []
    for dimension, length in ((1, 100000), (2, 1000), (3, 100)):
        deltas = sorted({n for n in (1, 10, 100, 1000, length) if n <= length})
        for delta in (None, *deltas):
            prefix = f"D_d{dimension}/" + ("batch" if delta is None else f"delta{delta}")
            rows = [row for row in run.rows(prefix) if is_repeat(row) and row.get("status") == "ok"]
            delay = [row["delay"] for row in rows if "delay" in row]
            summary = run.timed(prefix)
            generation = run.by_key.get(f"D_{dimension}d/generation")
            if generation and generation.get("status") != "ok":
                summary["status"] = "generation_" + generation.get("status", "error")
            groups.append(dict(id=prefix, dimensions=dimension, delta=delta, **summary,
                               delay=dict(normal_intervals=same_value(delay, "normal_intervals"),
                                          eof_intervals=same_value(delay, "eof_intervals"),
                                          mean_extra_bins=stats(row.get("mean_extra") for row in delay),
                                          max_extra_bins=stats(row.get("max_extra") for row in delay),
                                          eof_fraction=stats(row.get("eof_fraction") for row in delay))))
    return groups


def item_names(run, dataset):
    path = Path(dataset["metadata_path"])
    path = path if path.is_absolute() else ROOT / path
    if digest(path) != dataset["metadata_sha256"]:
        raise ValueError(f"Metadata changed: {path}")
    run.sources[str(path)] = dataset["metadata_sha256"]
    metadata = read_json(path)
    for key in ("crime_types", "offense_types", "complaint_types"):
        if key in metadata:
            return {int(value): name for name, value in metadata[key].items()}
    return {int(key): name for key, name in metadata.get("magnitude_bands", {}).items()}


def summarize_output(path, names, top_count):
    counts, representatives = Counter(), {}
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            pattern = tuple(sorted(row["pattern"]))
            if len(set(pattern)) != len(pattern):
                raise ValueError("Duplicate item inside output pattern")
            representative = (tuple(row["spatial_start"]), row["start"], row["end"])
            counts[pattern] += 1
            if pattern not in representatives or representative < representatives[pattern]:
                representatives[pattern] = representative
    examples = []
    for pattern, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top_count]:
        spatial, start, end = representatives[pattern]
        examples.append(dict(pattern=list(pattern), item_names=[names.get(item, str(item)) for item in pattern],
                             interval_components=count,
                             representative=dict(spatial_start=list(spatial), start=start, end=end)))
    multi_item = [pattern for pattern in counts if len(pattern) >= 2]
    visual_pattern = min(multi_item or counts, key=lambda pattern: (-counts[pattern], pattern)) if counts else None
    return dict(patterns=len(counts), intervals=sum(counts.values()), top_patterns=examples,
                pattern_length_histogram=dict(sorted(Counter(map(len, counts)).items())),
                visualization=dict(pattern=list(visual_pattern),
                                   item_names=[names.get(item, str(item)) for item in visual_pattern],
                                   interval_components=counts[visual_pattern],
                                   selection="Most interval components among patterns of length >=2; singleton fallback only if none. Lexicographic ID tie break.",
                                   projection="Existential projection of emitted covered cells onto time and the first spatial axis. Other spatial axes are eliminated.",
                                   clipping="No clipping to observed bounds; closed integer cells are displayed with upper edges +1.",
                                   interpretation="Co-occurrence of categories in an aggregated cell basket; does not establish simultaneous raw events.") if visual_pattern else None,
                ranking="Number of emitted interval components, then lexicographic item IDs; not support or union volume.")


def summarize_real(run, top_count):
    summaries = []
    for dataset in run.metadata["datasets"]:
        prefix = "E_" + dataset["id"]
        result = dict(id=dataset["id"], name=dataset["name"], **run.timed(prefix),
                      dataset=dataset, output=None)
        successful = [row for row in run.rows(prefix) if is_repeat(row) and row.get("status") == "ok"]
        if successful:
            selected = successful[0]
            path = Path(selected["job"]["output"])
            output = summarize_output(path, item_names(run, dataset), top_count)
            if output["intervals"] != selected.get("intervals"):
                raise ValueError(f"{prefix}: output interval count differs from measurement")
            output.update(path=str(path), sha256=digest(path), trial_key=selected["key"])
            run.sources[str(path)] = output["sha256"]
            result["output"] = output
            result["spans"] = selected["job"]["spans"]
            result["threshold"] = selected["job"]["threshold"]
            if output["visualization"]:
                output["visualization"]["window_spans"] = result["spans"]
                output["visualization"]["eliminated_axis_indices"] = list(range(2, len(result["spans"])))
        summaries.append(result)
    return summaries


def markdown_table(headers, rows):
    def cell(value):
        return str(value).replace("|", r"\|").replace("\n", " ")
    return ["| " + " | ".join(map(cell, headers)) + " |", "|" + "---|" * len(headers),
            *("| " + " | ".join(map(cell, row)) + " |" for row in rows)]


def markdown_report(report, report_dir):
    directory = Path(report["run_dir"])
    relative = lambda path: os.path.relpath(path, report_dir)
    lines = [f"# 修論新規実験: {report['run_id']}", "",
             f"基礎入力: [records.json](<{relative(directory / 'records.json')}>)。過去のDSAA・AROB実験の測定値は転記しない。",
             "時刻は計算カーネル区間の計測値。計算時間はwarmupとcounterを除いた成功反復の平均・標本標準偏差をJSONに保存する。",
             "最大RSSは成功した計時プロセスの最大値であり，計算カーネルだけの増分ではない。失敗・未取得・未定義の値を0で補わない。", "",
             f"[機械可読集計](report.json) / [全試行索引](trials.json) / [採用パラメータと全探索](accuracy_parameters.json)", ""]
    if report.get("real_followup"):
        followup = report["real_followup"]
        config = followup["config"]
        source = Path(followup["run_dir"]) / "records.json"
        lines += [f"実験Eは[延長再計測](<{relative(source)}>)の全試行に置き換えた。"
                  f"制限時間は1試行 {config.get('real_timeout_seconds', config['timeout_seconds']):,} 秒。"
                  f"プロセス木のメモリ上限は {config.get('real_memory_limit_bytes', config['memory_limit_bytes']) / 1024**3:g} GiB。"
                  "入力・窓・閾値・計測条件・バイナリの一致を検査し，元のEの成功値や失敗値は合算しない。", ""]
    lines += markdown_table(["実験", "全成功条件", "失敗を含む条件", "未完了条件", "宣言条件", "状態"],
                            [[row["stage"], row["completed_conditions"], row["failed_conditions"],
                              row["pending_conditions"], row["expected_conditions"], row["status"]]
                             for row in report["stage_summary"]])
    lines += ["", "条件内に1件でも失敗があれば失敗条件へ数える。has_failuresは実験全体の終了を意味せず，同じ条件内に未完了の試行が残ることもある。", "",
             "## 実験A", "",
             "同じGTに対する最良再現力をseedごとに選ぶ。未知データへの汎化性能を測る選択ではない。F1とJaccardは独立に最大化し，未完了の選択は平均に含めない。", ""]
    lines += markdown_table(["条件", "独立GTパターン", "長さ>=2", "長さ分布", "独立GT区間", "一致/成功反復", "成功/設定反復", "GT状態"],
                            [[case["id"], case["truth_patterns"], case["truth_multi_item_patterns"], case["truth_pattern_length_histogram"], case["truth_intervals"],
                              f"{case['proposed']['exact_match']['matched']}/{case['proposed']['successful_repeats']}",
                              counts(case["proposed"]), case["reference_status"]] for case in report["A"]["cases"]])
    lines += [""]
    lines += markdown_table(["条件", "手法", "F1平均(SD)", "有効条件", "Jaccard平均(SD)", "有効条件", "成功設定/宣言設定", "時間切れ", "利用不可"],
                            [[row["family"], row["method"], mean_sd(row["pattern_f1"]),
                              f"{row['pattern_f1']['n']}/{row['expected_conditions']}", mean_sd(row["region_jaccard"]),
                              f"{row['region_jaccard']['n']}/{row['expected_conditions']}",
                              f"{row['completed_parameters']}/{row['declared_parameters']}", row["statuses"].get("timeout", 0),
                              row["statuses"].get("unavailable", 0)] for row in report["A"]["aggregates"]])
    lines += ["", "F1最良設定におけるPrecisionとRecallを以下に示す。両指標とも同じF1採用試行の値であり，それぞれを再最適化しない。", ""]
    lines += markdown_table(["条件", "手法", "Precision平均(SD)", "有効条件", "Recall平均(SD)", "有効条件"],
                            [[row["family"], row["method"], mean_sd(row["pattern_precision"]),
                              f"{row['pattern_precision']['n']}/{row['expected_conditions']}", mean_sd(row["pattern_recall"]),
                              f"{row['pattern_recall']['n']}/{row['expected_conditions']}"] for row in report["A"]["aggregates"]])
    lines += ["", "### seed別採用設定", ""]
    for case in report["A"]["cases"]:
        lines += [f"- **{case['id']}**: GT={case['reference_status']}, patterns={case['truth_patterns']}, intervals={case['truth_intervals']}。"]
        for method, item in case["methods"].items():
            for task, metric in (("pattern", "f1"), ("region", "mean_jaccard")):
                selected = item[task]
                if selected:
                    path = directory / "trials" / selected["key"] / "job.json"
                    params = json.dumps(selected["params"], ensure_ascii=False, sort_keys=True)
                    lines += [f"  - {method} {task}: {metric}={selected[metric]:.6g}; `{params}`; [試行](<{relative(path)}>)。"]
    lines += ["", "## 実験B", "", "次元比較の設計変更は保留。dimension条件間の差を次元だけの効果と解釈しない。", ""]
    lines += markdown_table(["条件", "成功/反復", "平均ms", "標本SD(ms)", "最大RSS(MiB)", "状態"],
                            [[row["id"], counts(row), number(row["algorithm_seconds"]["mean"], scale=1000),
                              number(row["algorithm_seconds"]["std"], scale=1000),
                              number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20), row["status"]] for row in report["B"]])
    lines += ["", "## 実験C", ""]
    lines += markdown_table(["構成", "成功/反復", "平均(SD), ms", "Naive比速度", "窓評価回数", "削減率", "計時出力一致", "計数状態/一致"],
                            [[row["id"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                              number(row["speedup_vs_naive"], 2), row["counter"]["window_evaluations"],
                              number(row["evaluation_reduction_fraction"], 3), row["exact_match"],
                              f"{row['counter']['status']}/{row['counter']['exact_match']}"] for row in report["C"]])
    lines += ["", "計数ビルドの時間・メモリは計時反復の集計へ含めない。", "", "## 実験D", ""]
    lines += markdown_table(["条件", "成功/反復", "平均(SD), ms", "RSS(MiB)", "一致/成功", "通常平均追加遅延(SD)", "最大追加遅延", "EOF割合(SD)", "状態"],
                            [[row["id"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                              number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20),
                              "batch基準" if row["delta"] is None else f"{row['exact_match']['matched']}/{row['successful_repeats']}",
                              mean_sd(row["delay"]["mean_extra_bins"]), number(row["delay"]["max_extra_bins"]["max"], 0),
                              mean_sd(row["delay"]["eof_fraction"]), row["status"]] for row in report["D"]])
    lines += ["", "通常出力の追加遅延は emitted_at − end − 1 ビン。EOF出力は遅延集計から除き，割合を別記する。", "", "## 実験E", ""]
    lines += markdown_table(["データ", "成功/反復", "平均(SD), ms", "RSS(MiB)", "パターン数", "区間成分数", "状態"],
                            [[row["name"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                              number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20),
                              row["output"]["patterns"] if row["output"] else "--",
                              row["output"]["intervals"] if row["output"] else "--", row["status"]] for row in report["E"]])
    for row in report["E"]:
        if not row["output"]:
            continue
        lines += ["", f"### {row['name']}の抽出例", "",
                  f"[全区間JSONL](<{relative(row['output']['path'])}>)。区間成分数の多い順。同数ならID辞書順。支持度の順位ではない。", ""]
        lines += markdown_table(["ID", "アイテム名", "区間成分数", "代表空間開始点", "代表時間閉区間"],
                                [[example["pattern"], "; ".join(example["item_names"]), example["interval_components"],
                                  example["representative"]["spatial_start"],
                                  f"[{example['representative']['start']},{example['representative']['end']}]"]
                                 for example in row["output"]["top_patterns"]])
        if row["output"]["visualization"]:
            visual = row["output"]["visualization"]
            lines += ["", f"領域図の選択パターン: {visual['pattern']} ({'; '.join(visual['item_names'])})。",
                      "2アイテム以上のパターンから区間成分数の最多を選び，存在しない場合だけsingletonを用いる。",
                      "時間×第1空間軸への存在射影を表示し，他の空間軸は消去する。観測端では切らない。集約セル内のカテゴリ共存を表し，元イベントの同時発生を示すものではない。"]
    lines += ["", "## 来歴", "", f"生成UTC: {report['generated_at']}", "",
              f"集計スクリプトSHA-256: `{report['report_script_sha256']}`。入力ハッシュはreport.jsonのsource_sha256に保存。",
              "実行中のスナップショットでは未完了条件が残る。実験ごとの採用runはstage_run_directoriesに記録する。", ""]
    for path in report.get("artifacts", {}):
        try:
            Path(path).relative_to(report_dir)
        except ValueError:
            continue
        lines.append(f"- [{Path(path).name}](<{relative(path)}>)")
    return "\n".join(lines)


def completion_summary(report, records):
    summaries = []
    for stage in "ABCDE":
        outcomes = []
        if stage == "A":
            for case in report["A"]["cases"]:
                methods = list(case["methods"].values())
                proposed = case["proposed"]
                failed = (case["generation_status"] in FAILURE_STATUSES or case["reference_status"] in FAILURE_STATUSES
                          or bool(proposed["failures"]) or proposed["exact_match"]["mismatched"] > 0
                          or any(any(item["statuses"].get(status, 0) for status in FAILURE_STATUSES) for item in methods))
                complete = (case["reference_status"] == "ok" and proposed["status"] == "ok"
                            and proposed["exact_match"]["matched"] == proposed["expected_repeats"]
                            and all(item["selection_finalized"] and item["completed_parameters"] == item["declared_parameters"] for item in methods))
                outcomes.append("failed" if failed else "completed" if complete else "pending")
        else:
            for row in report[stage]:
                failed = bool(row["failures"]) or row["exact_match"]["mismatched"] > 0 or row["status"].startswith("generation_")
                complete = row["status"] == "ok"
                if stage == "C":
                    failed |= row["counter"]["status"] in FAILURE_STATUSES or row["counter"]["exact_match"] is False
                    complete &= row["counter"]["status"] == "ok" and row["counter"]["exact_match"] is True
                    complete &= row["exact_match"]["matched"] == row["expected_repeats"]
                elif stage == "D" and row["delta"] is not None:
                    complete &= row["exact_match"]["matched"] == row["expected_repeats"]
                elif stage == "E":
                    complete &= row["output"] is not None and row["intervals"]["consistent"]
                outcomes.append("failed" if failed else "completed" if complete else "pending")
        counts_by_condition = Counter(outcomes)
        counts_by_record = Counter(row.get("status", "unknown") for row in records if row["key"].startswith(stage))
        status = ("completed" if outcomes and counts_by_condition["completed"] == len(outcomes) else
                  "has_failures" if counts_by_condition["failed"] else "in_progress" if counts_by_record else "not_run")
        summaries.append(dict(stage=stage, status=status, expected_conditions=len(outcomes),
                              completed_conditions=counts_by_condition["completed"], failed_conditions=counts_by_condition["failed"],
                              pending_conditions=counts_by_condition["pending"], successful_records=counts_by_record["ok"],
                              **{f"{state}_records": counts_by_record[state] for state in FAILURE_STATUSES}))
    return summaries


def upsert_registry(path, report, report_dir):
    """Preserve unrelated registry rows and upsert one row per run/stage."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows, existing_fields = [], []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            existing_fields = reader.fieldnames or []
            rows = list(reader)
    replacements = [dict(run_id=report["run_id"], **summary,
                         report_path=os.path.relpath(Path(report_dir) / "report.json", ROOT),
                         source_run_dir=report.get("stage_run_directories", {}).get(summary["stage"], report["run_dir"]),
                         records_sha256=report["source_sha256"][str(Path(report.get("stage_run_directories", {}).get(summary["stage"], report["run_dir"])) / "records.json")],
                         updated_at_utc=report["generated_at"]) for summary in report["stage_summary"]]
    keys = {(row["run_id"], row["stage"]) for row in replacements}
    rows = [row for row in rows if (row.get("run_id"), row.get("stage")) not in keys]
    rows.extend(replacements)
    fields = list(dict.fromkeys(existing_fields + list(replacements[0])))
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def wait_for_completion(directory):
    directory = Path(directory).resolve()
    print(f'WAIT for completed measurements in {directory}', flush=True)
    while True:
        state_path = directory / 'stages.json'
        if state_path.exists():
            state = read_json(state_path)
            statuses = {row.get('status') for row in state.values()}
            if not statuses or statuses - {'running', 'finished'}:
                raise ValueError('measurement run is interrupted or has invalid stage state')
            if statuses == {'finished'}:
                return
        else:
            queue_path = directory / 'queue.json'
            if not queue_path.exists():
                raise ValueError('measurement run has neither stage state nor queue state')
            queue = read_json(queue_path)
            if queue.get('status') not in ('waiting', 'released'):
                raise ValueError('measurement queue is interrupted or invalid')
            if queue['status'] == 'released':
                released = datetime.fromisoformat(queue['released_at'])
                if (datetime.now(timezone.utc) - released).total_seconds() > 300:
                    raise ValueError('measurement run did not start within 300 seconds of queue release')
        time.sleep(10)


def build_paper(paper_dir, report_dir):
    paper_dir, report_dir = Path(paper_dir).resolve(), Path(report_dir).resolve()
    command = ['latexmk', '-interaction=nonstopmode', '-halt-on-error', '-outdir=out', 'main.tex']
    with (report_dir / 'latex-build.log').open('w') as log:
        result = subprocess.run(command, cwd=paper_dir, stdout=log, stderr=subprocess.STDOUT)
    log_path = paper_dir / 'out/main.log'
    log = log_path.read_text(errors='replace') if log_path.exists() else ''
    problems = re.findall(r'^.*(?:undefined references|Citation .* undefined|Reference .* undefined|Overfull \\[hv]box).*$', log, re.MULTILINE)
    pdf = paper_dir / 'out/main.pdf'
    ok = result.returncode == 0 and pdf.exists() and log_path.exists() and not problems
    validation = dict(status='ok' if ok else 'error', command=command, returncode=result.returncode,
                      checked_at=datetime.now(timezone.utc).isoformat(), problems=problems,
                      pdf=str(pdf), pdf_sha256=digest(pdf) if pdf.exists() else None)
    save_json(report_dir / 'paper_validation.json', validation)
    if not ok:
        raise RuntimeError(f'paper build or reference/layout validation failed: {report_dir / "paper_validation.json"}')
    return validation


def build_report(run_dir, metadata_path=None, top_count=5, real_run_dir=None):
    run = Run(run_dir, metadata_path)
    if real_run_dir is not None:
        run.replace_real_trials(real_run_dir)
    report = dict(schema_version=1, run_id=(Path(real_run_dir).resolve().name if real_run_dir else run.directory.name), run_dir=str(run.directory),
                  stage_run_directories=run.stage_directories, real_followup=run.real_followup,
                  resource_policy_changes=run.resource_policy_changes,
                  generated_at=datetime.now(timezone.utc).isoformat(), report_script_sha256=digest(__file__),
                  config=run.config, record_statuses=dict(Counter(row.get("status", "unknown") for row in run.records)),
                  conventions=dict(time="Mean of successful non-warmup timing repeats, kernel seconds; counter build excluded.",
                                   memory="Maximum of kernel process high-water RSS across successful timing repeats; tree sampling is separate.",
                                   undefined="null / --, never imputed as zero", top_patterns=top_count),
                  A=summarize_accuracy(run), B=summarize_performance(run), C=summarize_ablation(run),
                  D=summarize_streaming(run), E=summarize_real(run, top_count))
    report["source_sha256"] = run.sources
    report["stage_summary"] = completion_summary(report, run.records)
    return report, run.records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--real-run-dir", type=Path,
                        help="Replace E with an explicit rerun of the same inputs, parameters and binary.")
    parser.add_argument('--wait-for-completion', action='store_true',
                        help='Wait for the selected rerun (or base run) before generating artifacts.')
    parser.add_argument('--build-paper', action='store_true',
                        help='Build the manuscript after generation and check references and overfull boxes.')
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--report-dir", type=Path)
    parser.add_argument("--paper-dir", type=Path, default=ROOT / "paper/5_修士論文")
    parser.add_argument("--top-patterns", type=int, default=5)
    parser.add_argument("--no-figures", action="store_true")
    parser.add_argument("--registry", type=Path, default=ROOT / "experiments/registry/experiments.csv")
    parser.add_argument("--no-registry", action="store_true")
    args = parser.parse_args()
    if args.top_patterns < 1:
        parser.error("--top-patterns must be positive (display examples only; extraction has no length cap)")
    if args.build_paper and args.no_figures:
        parser.error('--build-paper requires figure generation')
    if args.wait_for_completion:
        wait_for_completion(args.real_run_dir or args.run_dir)
    report, records = build_report(args.run_dir, args.metadata, args.top_patterns, args.real_run_dir)
    report_dir = (args.report_dir or ROOT / "experiments/reports" / report["run_id"]).resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    table_dir = args.paper_dir / "table"
    table_dir.mkdir(parents=True, exist_ok=True)
    archive_tables = report_dir / "tables"
    archive_tables.mkdir(exist_ok=True)
    artifacts = []
    for name, source in latex_tables(report).items():
        for directory in (archive_tables, table_dir):
            path = directory / f"thesis_results_{name}.tex"
            path.write_text(source, encoding="utf-8")
            artifacts.append(str(path.resolve()))
    if not args.no_figures:
        figure_dir = args.paper_dir / "images"
        figure_dir.mkdir(parents=True, exist_ok=True)
        archive_figures = report_dir / "figures"
        archive_figures.mkdir(exist_ok=True)
        figures = make_figures(report, archive_figures)
        artifacts += figures
        for source in figures:
            target = figure_dir / Path(source).name
            shutil.copyfile(source, target)
            artifacts.append(str(target.resolve()))
    report["artifacts"] = {path: digest(path) for path in artifacts}
    save_json(report_dir / "trials.json", records)
    save_json(report_dir / "accuracy_parameters.json", report["A"]["cases"])
    save_json(report_dir / "report.json", report)
    (report_dir / "report.md").write_text(markdown_report(report, report_dir), encoding="utf-8")
    if not args.no_registry:
        upsert_registry(args.registry, report, report_dir)
    if args.build_paper:
        build_paper(args.paper_dir, report_dir)
    print(json.dumps(dict(report=str(report_dir / "report.json"), markdown=str(report_dir / "report.md"),
                          registry=None if args.no_registry else str(args.registry),
                          records=len(records), artifacts=artifacts), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
