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


ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("Naive", "Stride-only", "Pruning-only", "Full")
SHAPES = ("rectangle", "moving", "intermittent", "expanding")
DISPLAY_METHODS = {"MZoom": "M-Zoom", "STCP-Miner": "STCP"}
FAILURE_STATUSES = ("timeout", "memory_limit", "unavailable", "error", "invalid_output")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    sha = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def save_json(path, data):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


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
        binary = "apriori_window_md/target/release/thesis_worker"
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


def number(value, decimals=3, scale=1):
    if value is None:
        return "--"
    scaled = value * scale
    if scaled and abs(scaled) < 10 ** (-decimals):
        return f"{scaled:.{max(2, decimals - 1)}e}"
    return f"{scaled:,.{decimals}f}"


def mean_sd(summary, decimals=3, scale=1):
    if summary["mean"] is None:
        return "--"
    return f"{number(summary['mean'], decimals, scale)} ({number(summary['std'], decimals, scale)})"


def counts(row):
    return f"{row['successful_repeats']}/{row['expected_repeats']}"


def short_params(method, selected):
    if selected is None:
        return "--"
    params = selected["params"]
    orders = {"LPFIM": ("min_support_rate", "max_gap", "min_duration"),
              "LPPM": ("max_period", "min_duration", "max_spill"),
              "RPM": ("max_period",), "Colocation": ("min_pi",),
              "MZoom": ("density_measure", "top_k"),
              "D-Cube": ("density_measure", "top_k", "mass_threshold"),
              "CatchCore": ("hs", "p", "cons", "etas"),
              "ST-DBSCAN": ("eps_time", "eps_space", "min_pts"), "LISA": ("weight",)}
    if method not in orders:
        return json.dumps({key: value for key, value in params.items() if not key.startswith("_")}, sort_keys=True)
    values = [params.get(key) for key in orders[method]]
    labels = ["--" if value is None else f"{value:.6g}" if isinstance(value, float) else str(value) for value in values]
    return labels[0] if len(labels) == 1 else "(" + ", ".join(labels) + ")"


def tex(value):
    substitutions = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
                     "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(substitutions.get(character, character) for character in str(value))


def longtable(caption, label, columns, headings, rows, note=""):
    header = " & ".join(tex(heading) for heading in headings) + r" \\"
    lines = ["% Generated by experiments/thesis/report.py from the named fresh run.",
             r"\begingroup\footnotesize", r"\setlength{\tabcolsep}{3pt}",
             f"\\begin{{longtable}}{{{columns}}}", f"\\caption{{{tex(caption)}}}\\label{{{label}}}\\\\",
             r"\toprule", header, r"\midrule", r"\endfirsthead", r"\toprule", header,
             r"\midrule", r"\endhead", r"\bottomrule", r"\endfoot"]
    lines += [" & ".join(tex(cell) for cell in row) + r" \\" for row in rows]
    lines += [r"\end{longtable}"]
    if note:
        lines += [tex(note) + r"\par"]
    return "\n".join(lines + [r"\endgroup", ""])


def real_result_text(report):
    """Generate factual E prose from the same measurements as the tables."""
    rows = report['E']
    completed = [row for row in rows if row['status'] == 'ok']
    ja = f"実験Eでは，{len(rows)}データ中{len(completed)}データで規定の計時反復を完了した。"
    en = f"Experiment E completed all prescribed timing repetitions for {len(completed)} of {len(rows)} datasets."
    for row in completed:
        if row['output']:
            count = row['output']['patterns']
            ja += f"{row['name']}では{count:,}パターンを抽出した。"
            en += f" {row['name']} yielded {count:,} patterns."
    failures = Counter(row['status'] for row in rows if row['status'] != 'ok')
    labels = {'timeout': '時間上限', 'memory_limit': 'メモリ上限', 'partial': '一部反復のみ成功',
              'incomplete': '計時反復未完了', 'not_run': '未実行', 'error': '実行エラー',
              'invalid_output': '出力検証失敗', 'unavailable': '実装利用不可'}
    if failures:
        ja += '未完了条件の内訳は，' + '，'.join(f'{labels.get(s, s)}{n}件' for s, n in sorted(failures.items())) + 'である。'
        en += ' Remaining dataset statuses were ' + ', '.join(f'{s.replace("_", " ")}: {n}' for s, n in sorted(failures.items())) + '.'
    macros = ('% Generated from the selected experiment E records.\n'
              + r'\newcommand{\ThesisRealSummaryJA}{' + tex(ja) + '}\n'
              + r'\newcommand{\ThesisRealSummaryEN}{' + tex(en) + '}\n')
    config = (report.get('real_followup') or {}).get('config', report['config'])
    limit = config.get('real_timeout_seconds', config.get('timeout_seconds'))
    memory = config.get('real_memory_limit_bytes', config.get('memory_limit_bytes'))
    paragraphs = [tex(f"以下は実験Eの採用run {Path(report['stage_run_directories']['E']).name} の保存結果である。")]
    if limit is not None and memory is not None:
        paragraphs.append(tex(f'1試行の時間上限は{limit:,}秒，プロセス木のメモリ上限は{memory / 1024**3:g} GiBである。'))
    changes = (report.get('real_followup') or {}).get('resource_policy_changes', report.get('resource_policy_changes', []))
    if changes:
        paragraphs.append(tex('実行中に時間上限を変更した記録を保存した。変更前に完了し，新上限以内で終了していた試行は元の測定値を保持した。変更時点ですでに新上限を超えていた試行はタイムアウトとして終了し，以後の試行には新上限を適用した。'))
    for row in rows:
        prefix = f"{row['name']}は計時{row['expected_repeats']}反復中{row['successful_repeats']}反復が正常終了した。"
        if row['successful_repeats']:
            prefix += (f"平均採掘時間は{mean_sd(row['algorithm_seconds'], scale=1000)} ms（括弧内は標本標準偏差），"
                       f"計時プロセスの最大RSSは{number(row['peak_rss_bytes']['max'], 1, 1 / 2**20)} MiBであった。")
        if row['output']:
            out = row['output']
            prefix += f"代表成功試行の全出力は{out['patterns']:,}パターン・{out['intervals']:,}区間成分である。"
            histogram = out.get('pattern_length_histogram', {})
            if histogram:
                prefix += '長さ別パターン数は' + '，'.join(f'{k}：{v:,}' for k, v in histogram.items()) + 'であった。'
        for failure in row['failures']:
            kind = 'ウォームアップ' if failure['key'].endswith('/warmup') else '計時試行'
            prefix += (f"{kind}は{labels.get(failure['status'], failure['status'])}となり，"
                       f"終了までの経過時間は{number(failure.get('wall_seconds'), 2)}秒であった。")
            if failure.get('timeout_policy_changed_during_trial'):
                prefix += 'この経過時間は上限変更前の実行を含む。変更時点ですでに新上限を超えていたため終了した試行であり，新上限の時刻で打ち切った試行とは区別する。'
        if row['status'] != 'ok':
            prefix += '未完了の反復を成功に数えず，打切りの経過時間を採掘完了時間として扱わない。'
        paragraphs.append(tex(prefix))
    return macros, '\n\n'.join(paragraphs) + '\n'


def latex_tables(report):
    a = report["A"]["aggregates"]
    accuracy = [[row["family"].replace("_", "/"), DISPLAY_METHODS.get(row["method"], row["method"]),
                 mean_sd(row["pattern_f1"]), f"{row['pattern_f1']['n']}/{row['expected_conditions']}",
                 mean_sd(row["region_jaccard"]), f"{row['region_jaccard']['n']}/{row['expected_conditions']}"] for row in a]
    precision_recall = [[row["family"].replace("_", "/"), DISPLAY_METHODS.get(row["method"], row["method"]),
                         mean_sd(row["pattern_precision"]), f"{row['pattern_precision']['n']}/{row['expected_conditions']}",
                         mean_sd(row["pattern_recall"]), f"{row['pattern_recall']['n']}/{row['expected_conditions']}"] for row in a]
    coverage = [[row["family"].replace("_", "/"), DISPLAY_METHODS.get(row["method"], row["method"]),
                 f"{row['completed_parameters']}/{row['declared_parameters']}", row["statuses"].get("timeout", 0),
                 row["statuses"].get("memory_limit", 0), row["statuses"].get("unavailable", 0), row["missing_parameters"]] for row in a]
    exact = []
    for case in report["A"]["cases"]:
        proposed = case["proposed"]
        status = proposed["status"] if case["reference_status"] == "ok" else "GT:" + case["reference_status"]
        label = case["family"].replace("_", "/") + "/" + str(case["seed"])
        exact.append([label, number(case["truth_patterns"], 0), number(case["truth_multi_item_patterns"], 0), number(case["truth_intervals"], 0),
                      f"{proposed['exact_match']['matched']}/{proposed['successful_repeats']}", counts(proposed), status])
    result = {"A": longtable("実験A：独立GTと提案手法の全区間一致", "tab:thesis_results_a_exact", "lrrrrrl",
                              ["条件", "全GT", "長さ>=2", "GT区間", "一致/成功", "n", "状態"], exact,
                              "全GTは独立GTのパターン数，長さ>=2はそのうち複数アイテムを含む数。全パターン・空間開始点・時間区間成分を提案手法と照合する。一致欄の0/0は未検証。nは成功反復数/設定反復数。singletonだけの条件を埋込み複数アイテムパターンの復元と解釈しない。")
                  + longtable("実験A：seedごとに選択した最良再現設定の平均（標本SD）", "tab:thesis_results_a", "llrrrr",
                              ["条件", "手法", "F1 (SD)", "n", "Jaccard (SD)", "n"], accuracy,
                              "F1とJaccardの採用設定は別々に選択する。括弧内はseed間の標本標準偏差，nの分母は宣言したseed数。--は未定義・未取得・対象外を表し，n=1のSDは未定義とする。既知パターンを入力するLISAとST-DBSCANにはパターンF1を付けない。非零の小値は科学表記で示す。")
                  + longtable("実験A：F1最良設定におけるPrecisionとRecall（平均・標本SD）", "tab:thesis_results_a_precision_recall", "llrrrr",
                              ["条件", "手法", "Precision (SD)", "n", "Recall (SD)", "n"], precision_recall,
                              "各seedのF1を最大化した同じ試行のPrecisionとRecallを示す。PrecisionとRecallをそれぞれ再最適化しない。括弧内はseed間の標本SD，nは有効条件数/宣言seed数。--は対象外・未取得・未定義を表す。")
                  + longtable("実験A：パラメータ探索の実行状況", "tab:thesis_results_a_coverage", "llrrrrr",
                              ["条件", "手法", "成功/設定", "時間切れ", "メモリ", "利用不可", "記録なし"], coverage,
                              "STCP-Minerは入力ごとに1回の入手可否確認を記録しており，パラメータ探索は行っていない。利用不可を0点とは扱わない。その他のエラー，seed別採用値，全設定の状態は機械可読レポートに保存する。")}
    result["B"] = longtable("実験B：計算時間と最大RSS", "tab:thesis_results_b", "lrrrl",
                             ["条件", "n", "時間(SD), ms", "RSS, MiB", "状態"],
                             [[row["id"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                               number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20), row["status"]] for row in report["B"]],
                             "warmupを除外した成功反復の平均と標本SD。nは成功反復数/設定反復数。RSSは同じ計時プロセス群で観測した最大値。次元比較の条件設計は保留であり，次元だけの因果効果とは解釈しない。")
    result["C"] = longtable("実験C：高速化と窓評価回数", "tab:thesis_results_c", "lrrrrr",
                             ["構成", "n", "時間(SD), ms", "速度比", "窓評価回数", "削減率(%)"],
                             [[row["id"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                               number(row["speedup_vs_naive"], 2), number(row["counter"]["window_evaluations"], 0),
                               number(row["evaluation_reduction_fraction"], 3, 100)] for row in report["C"]],
                             "時間は成功反復の平均（標本SD），nは成功数/設定数。速度比はNaiveの平均時間を各構成の平均時間で割った値。窓評価回数は計数専用ビルドで測定し，その実行時間を平均へ混ぜない。出力一致の検査状態は実行レポートに記録する。")
    result["D"] = longtable("実験D：計算時間，最大RSS，バッチとの全区間一致", "tab:thesis_results_d", "llrrrr",
                             ["次元", "更新間隔", "n", "時間(SD), ms", "RSS, MiB", "一致/成功"],
                             [[row["dimensions"], "batch" if row["delta"] is None else row["delta"], counts(row),
                               mean_sd(row["algorithm_seconds"], scale=1000),
                               number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20),
                               "基準" if row["delta"] is None else f"{row['exact_match']['matched']}/{row['successful_repeats']}"] for row in report["D"]],
                             "時間は成功反復の平均（標本SD），nは成功数/設定数。RSSは計時プロセス群の最大値。一致欄は成功した計時反復のうちバッチとの全成分一致を確認した数。0/0は未検証。")
    result["D"] += longtable("実験D：通常出力の遅延とEOF出力の割合", "tab:thesis_results_d_delay", "llrrrrr",
                              ["次元", "更新間隔", "通常区間", "EOF区間", "遅延(SD)", "最大遅延", "EOF(SD), %"],
                              [[row["dimensions"], row["delta"], number(row["delay"]["normal_intervals"]["value"], 0),
                                number(row["delay"]["eof_intervals"]["value"], 0),
                                mean_sd(row["delay"]["mean_extra_bins"], 2), number(row["delay"]["max_extra_bins"]["max"], 0),
                                mean_sd(row["delay"]["eof_fraction"], 1, 100)] for row in report["D"] if row["delta"] is not None],
                              "通常出力の追加遅延は emitted_at-end-1（時間ビン）。各反復の平均遅延を集計し，括弧内に反復間の標本SDを示す。EOF出力は遅延平均から除き，区間総数に対する割合を別記する。区間数は成功反復間で一致した値。")
    result["E"] = longtable("実験E：実データでの抽出結果", "tab:thesis_results_e", "lrrrrr",
                             ["データ", "n", "時間(SD), ms", "RSS, MiB", "パターン", "区間成分"],
                             [[row["name"], counts(row), mean_sd(row["algorithm_seconds"], scale=1000),
                               number(row["peak_rss_bytes"]["max"], 1, 1 / 2**20),
                               number(row["output"]["patterns"] if row["output"] else None, 0),
                               number(row["output"]["intervals"] if row["output"] else None, 0)] for row in report["E"]],
                             "時間は成功反復の平均（標本SD），nは成功数/設定数。RSSは計時プロセス群の最大値。区間成分は空間開始点ごとの出力区間数であり，被覆セル数ではない。失敗条件の空欄を0パターンと解釈しない。")
    examples = []
    for row in report["E"]:
        if not row["output"]:
            continue
        for example in row["output"]["top_patterns"]:
            representative = example["representative"]
            names = "; ".join(f"{item}={name}" for item, name in zip(example["pattern"], example["item_names"]))
            region = f"{representative['spatial_start']}; [{representative['start']},{representative['end']}]"
            examples.append([row["name"], names, example["interval_components"], region])
    result["E_patterns"] = longtable("実験E：抽出パターンの例", "tab:thesis_results_e_patterns",
                                      r"p{0.12\linewidth}p{0.43\linewidth}rp{0.24\linewidth}",
                                      ["データ", "IDとアイテム名", "区間数", "代表空間開始点・時間区間"], examples,
                                      "表示例は出力区間成分数の降順，同数ならID辞書順。支持度の順位ではない。代表例は空間開始点，時間区間の辞書順で一つを選び，全出力はrun内のJSONLに保存する。")
    parameters = [[case["family"].replace("_", "/"), case["seed"], DISPLAY_METHODS.get(method, method),
                   short_params(method, item["pattern"]), short_params(method, item["region"])]
                  for case in report["A"]["cases"] for method, item in case["methods"].items()]
    result["A_params"] = longtable("実験A：seed別・評価目的別の採用パラメータ", "tab:thesis_results_a_params",
                                   r"p{0.18\linewidth}rp{0.14\linewidth}p{0.26\linewidth}p{0.26\linewidth}",
                                   ["条件", "seed", "手法", "パターン用", "領域用"], parameters,
                                   "略記の順序は，LPFIMが（支持率，分割閾値，最小区間長），LPPMが（最大周期，最小継続長，最大累積超過量），RPMが最大周期，Colocationが参加率閾値，M-Zoomが（密度指標，ブロック数），D-Cubeが（密度指標，ブロック数，質量閾値），CatchCoreが（hs, p, cons, etas），ST-DBSCANが（時間距離，空間距離，最小点数），LISAが近傍規則である。--は採用値なし・評価対象外。RPMの最小出現数と再帰回数，LISAの置換回数とシード，Colocationの半径，D-Cubeの選択方針など省略した値も全設定JSONに保存する。圧縮出力の指定は表示から除く。")
    result['E_summary'], result['E_text'] = real_result_text(report)
    return result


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


def project_rows(rows, pattern, spatial_span):
    """Project covered cells, merging time intervals at each first-axis start.

    Rectangles use half-open drawing edges for closed integer cells. Merging
    here changes only the visualization union, never the reported number of
    original interval components. No observation bounds are consulted.
    """
    pattern = tuple(pattern)
    intervals_by_start = defaultdict(list)
    components = 0
    for row in rows:
        if tuple(sorted(row["pattern"])) != pattern:
            continue
        if not row["spatial_start"]:
            raise ValueError("Time-space projection requires a spatial axis")
        components += 1
        intervals_by_start[row["spatial_start"][0]].append((row["start"], row["end"] + 1))
    rectangles = []
    for start, intervals in sorted(intervals_by_start.items()):
        merged = []
        for left, right in sorted(intervals):
            if merged and left <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], right))
            else:
                merged.append((left, right))
        rectangles.extend((left, right, start, start + spatial_span + 1) for left, right in merged)
    return dict(rectangles=rectangles, source_components=components)


def make_figures(report, output_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Rectangle
    from matplotlib.ticker import MaxNLocator
    import numpy as np
    import textwrap

    # A 6.4-inch figure scales to about 92% at the thesis's 15-cm text width.
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42,
                         "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 9,
                         "ytick.labelsize": 9, "legend.fontsize": 9, "figure.titlesize": 9,
                         "lines.linewidth": 1.2, "lines.markersize": 4.5})
    artifacts = []

    def means_and_errors(summaries, scale=1):
        values = [summary["mean"] * scale if summary["mean"] is not None else np.nan for summary in summaries]
        errors = [summary["std"] * scale if summary["std"] is not None else np.nan for summary in summaries]
        # Undefined SD (for example n=1) is omitted, not plotted as zero.
        return values, errors if any(np.isfinite(value) for value in errors) else None

    def save(fig, suffix):
        path = output_dir / f"thesis_results_{suffix}.pdf"
        fig.savefig(path, bbox_inches="tight", metadata={"Title": f"{report['run_id']}: Experiment {suffix}",
                                                        "CreationDate": None, "ModDate": None})
        plt.close(fig)
        artifacts.append(str(path))

    aggregates = report["A"]["aggregates"]
    if any(row[key]["n"] for row in aggregates for key in ("pattern_f1", "region_jaccard")):
        families = list(dict.fromkeys(row["family"] for row in aggregates))
        methods = list(dict.fromkeys(row["method"] for row in aggregates))
        fig, axes = plt.subplots(2, 1, figsize=(6.4, 7.0), layout="constrained")
        for axis, metric, title in zip(axes, ("pattern_f1", "region_jaccard"), ("Best pattern F1", "Best region Jaccard")):
            matrix = np.full((len(methods), len(families)), np.nan)
            for row in aggregates:
                y, x = methods.index(row["method"]), families.index(row["family"])
                if row[metric]["mean"] is not None:
                    matrix[y, x] = row[metric]["mean"]
                    axis.text(x, y, f"{number(matrix[y, x])}\n{row[metric]['n']}/{row['expected_conditions']}", ha="center", va="center", fontsize=8, linespacing=1.0,
                              color="white" if matrix[y, x] > .6 else "black")
            cmap = plt.get_cmap("YlGnBu").copy()
            cmap.set_bad("#e5e5e5")
            heatmap = axis.imshow(np.ma.masked_invalid(matrix), vmin=0, vmax=1, cmap=cmap, aspect="auto")
            axis.set(xticks=range(len(families)), xticklabels=[family.replace("A2_", "A2\n") for family in families],
                     yticks=range(len(methods)), yticklabels=[DISPLAY_METHODS.get(method, method) for method in methods], title=title)
            axis.tick_params(axis="x", labelsize=9)
            fig.colorbar(heatmap, ax=axis, fraction=.035)
        fig.suptitle("Per-seed optimum, then mean; labels: score and valid seeds.\n"
                     "Grey: unavailable or not applicable.", fontsize=9)
        save(fig, "A")

    available = [row for row in report["B"] if row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, axes = plt.subplots(2, 2, figsize=(6.4, 5.2), layout="constrained")
        settings = [("dimension", "(a) Dimension (design deferred)", "Dimensions", "linear"),
                    ("time", "(b) Time-axis scale", "Time-axis bins", "log"),
                    ("space", "(c) Spatial scale", "Spatial-axis bins", "log"),
                    ("items", "(d) Item count", "Distinct items", "linear")]
        for axis, (group, title, xlabel, xscale) in zip(axes.flat, settings):
            prefix = "B_" + group
            rows = sorted((row for row in report["B"] if row["id"].startswith(prefix)),
                          key=lambda row: int(row["id"].removeprefix(prefix)))
            x = [int(row["id"].removeprefix(prefix)) for row in rows]
            values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
            axis.set(title=title, xlabel=xlabel, ylabel="Algorithm time (ms)", xscale=xscale)
            if any(np.isfinite(value) for value in values):
                axis.errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, color="#3977a8")
                axis.set_yscale("log")
                if xscale == "linear":
                    axis.set_xticks(x)
                axis.grid(alpha=.2)
            else:
                axis.text(.5, .5, "No successful timing trial", transform=axis.transAxes,
                          ha="center", va="center", fontsize=9)
                axis.set_xticks([])
                axis.set_yticks([])
        fig.suptitle("Algorithm time: mean and sample SD of successful repeats.\n"
                     "Missing conditions and repeat counts are listed in the tables.", fontsize=9)
        save(fig, "B")

    available = [row for row in report["C"] if row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.4), layout="constrained")
        rows = report["C"]
        x = np.arange(len(rows))
        labels = [row["id"].replace("-only", "-\nonly") for row in rows]
        values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
        axes[0].bar(x, values, yerr=errors, capsize=2.5, color="#3977a8")
        axes[0].set(ylabel="Algorithm time (ms)", yscale="log", title="(a) Timing")
        axes[1].bar(x, [row["counter"]["window_evaluations"] if row["counter"]["status"] == "ok" else np.nan for row in rows], color="#4b9477")
        axes[1].set(ylabel="Window evaluations", yscale="log", title="(b) Separate count build")
        for axis in axes:
            axis.set_xticks(x, labels)
            axis.grid(axis="y", alpha=.2)
        fig.suptitle("Timing mean and sample SD; counts use a separate build.", fontsize=9)
        save(fig, "C")

    available = [row for row in report["D"] if row["delta"] is not None and row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, panels = plt.subplots(2, 2, figsize=(6.4, 5.4), layout="constrained")
        axes = list(panels.flat)
        for dimension in (1, 2, 3):
            if not any(row["dimensions"] == dimension for row in available):
                continue
            rows = sorted((row for row in report["D"] if row["dimensions"] == dimension and row["delta"] is not None),
                          key=lambda row: row["delta"])
            x = [row["delta"] for row in rows]
            values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
            curve = axes[0].errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, label=f"d={dimension}")
            color = curve.lines[0].get_color()
            memory = [row["peak_rss_bytes"]["max"] / 2**20 if row["peak_rss_bytes"]["max"] is not None else np.nan for row in rows]
            axes[1].plot(x, memory, "o-", color=color, label=f"d={dimension}")
            batch = next(row for row in report["D"] if row["dimensions"] == dimension and row["delta"] is None)
            if batch["algorithm_seconds"]["mean"] is not None:
                axes[0].hlines(batch["algorithm_seconds"]["mean"] * 1000, min(x), max(x), colors=color, linestyles="dashed", alpha=.7)
            if batch["peak_rss_bytes"]["max"] is not None:
                axes[1].hlines(batch["peak_rss_bytes"]["max"] / 2**20, min(x), max(x), colors=color, linestyles="dashed", alpha=.7)
            for axis, metric in zip(axes[2:], ("mean_extra_bins", "eof_fraction")):
                values, errors = means_and_errors([row["delay"][metric] for row in rows])
                axis.errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, color=color, label=f"d={dimension}")
        labels = [("(a) Timing", "Algorithm time (ms)"), ("(b) Memory", "Maximum RSS (MiB)"),
                  ("(c) Normal-output delay", "Extra delay (bins)"), ("(d) EOF output", "EOF interval fraction")]
        for axis, (title, label) in zip(axes, labels):
            axis.set(title=title, xscale="log", xlabel="Scan interval (bins)", ylabel=label)
            axis.grid(alpha=.2)
        axes[0].set_yscale("log")
        axes[1].set_yscale("log")
        axes[0].legend()
        axes[3].set_ylim(-.02, 1.02)
        fig.suptitle("Dashed: batch. Error bars: sample SD. Delay excludes EOF.\n"
                     "RSS: maximum process high-water mark.", fontsize=9)
        save(fig, "D")
    available = [row for row in report["E"] if row["output"] and row["output"]["visualization"]
                 and len(row["spans"]) >= 2]
    if available:
        columns = 2 if len(available) > 2 else 1
        panel_rows = math.ceil(len(available) / columns)
        height = 3.4 if panel_rows == 1 else 2.4 * panel_rows + .6
        fig, axes = plt.subplots(panel_rows, columns,
                                 figsize=(6.4, height),
                                 squeeze=False, layout="constrained")
        for axis, row in zip(axes.flat, available):
            visual = row["output"]["visualization"]
            with Path(row["output"]["path"]).open(encoding="utf-8") as stream:
                projection = project_rows((json.loads(line) for line in stream if line.strip()),
                                          visual["pattern"], row["spans"][1])
            if projection["source_components"] != visual["interval_components"]:
                raise ValueError("Projection source count differs from successful output summary")
            rectangles = projection["rectangles"]
            patches = [Rectangle((t0, x0), t1 - t0, x1 - x0) for t0, t1, x0, x1 in rectangles]
            axis.add_collection(PatchCollection(patches, facecolor="#3977a8", edgecolor="none", antialiased=False))
            time_bounds = [min(rect[0] for rect in rectangles), max(rect[1] for rect in rectangles)]
            spatial_bounds = [min(rect[2] for rect in rectangles), max(rect[3] for rect in rectangles)]
            spatial_name = row["dataset"].get("axes", [{}, {}])[1].get("name", "first spatial axis")
            axis.set(xlim=time_bounds, ylim=spatial_bounds, xlabel="Time bin",
                     ylabel=spatial_name.replace("_", " ").capitalize() + " bin",
                     title=textwrap.fill(f"{row['name']} | pattern {visual['pattern']}", width=38 if columns == 2 else 70))
            axis.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
            axis.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
            visual.update(figure="thesis_results_E.pdf", projected_rectangles=len(rectangles),
                          plotted_time_bounds=time_bounds, plotted_spatial_bounds=spatial_bounds)
        for axis in list(axes.flat)[len(available):]:
            axis.set_visible(False)
        fig.suptitle("Existential projection; no clipping to observed bounds.\n"
                     "Cell-level category co-occurrence, not simultaneous raw events.", fontsize=9)
        save(fig, "E")
    else:
        # Replace any previous E figure, so a failed rerun cannot leave a stale
        # successful real-data visualization in the manuscript.
        fig, axis = plt.subplots(figsize=(6.4, 2.0), layout='constrained')
        axis.axis('off')
        axis.text(.5, .5, 'No successful real-data timing output available.\n'
                  'See the trial statuses in the results table.', ha='center', va='center')
        save(fig, 'E')
    return artifacts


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
    parser.add_argument("--paper-dir", type=Path, default=ROOT / "paper/高安奏多")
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
