"""Regression checks for scientific aggregation; no miners or plots are run."""

import copy
import csv
import hashlib
import json
from pathlib import Path
import pickle

import pytest

from experiments.thesis import report


PARAMETERS = [dict(min_support_rate=.1, max_gap=10, min_duration=10),
              dict(min_support_rate=.2, max_gap=30, min_duration=100)]


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture
def run_dir_factory(tmp_path):
    serial = 0

    def create(records=(), best=None, datasets=(), config=None):
        nonlocal serial
        directory = tmp_path / f"run-{serial}"
        serial += 1
        directory.mkdir()
        write_json(directory / "config.json", config or dict(
            seeds=[42, 55], repeats=3, grids_1d={"LPFIM": PARAMETERS}, grids_md={}))
        write_json(directory / "records.json", list(records))
        write_json(directory / "metadata.json", dict(datasets=list(datasets)))
        write_json(directory / "environment.json", dict(platform="isolated test fixture"))
        for case, values in (best or {}).items():
            write_json(directory / f"{case}_best.json", values)
        return directory

    return create


@pytest.fixture
def reference_factory(tmp_path):
    serial = 0

    def create(patterns=((1,), (1, 2)), key="A1_seed42/reference"):
        nonlocal serial
        path = tmp_path / f"truth-{serial}.pkl"
        serial += 1
        path.write_bytes(pickle.dumps(dict(regions={tuple(pattern): {(0,)} for pattern in patterns}, blocks={})))
        return dict(key=key, status="ok", patterns=len(patterns), intervals=len(patterns), job=dict(output=str(path)))

    return create


def baseline(index, f1, jaccard, status="ok"):
    return dict(key=f"A1_seed42/LPFIM/grid{index:03}", status=status,
                job=dict(params=copy.deepcopy(PARAMETERS[index])),
                pattern=dict(f1=f1), region=dict(mean_jaccard=jaccard))


def winners(rows, pattern_index=1, region_index=0):
    selected = dict(declared=2, attempted=2)
    for task, index in (("pattern", pattern_index), ("region", region_index)):
        if index is not None:
            row = rows[index]
            selected[task] = dict(key=row["key"], params=copy.deepcopy(row["job"]["params"]), **row[task])
    return {"A1_seed42": {"LPFIM": selected}}


def test_timing_excludes_warmup_counter_and_failed_repeat():
    rows = [dict(key="B_time100/warmup", status="ok", algorithm_seconds=1000, peak_rss_bytes=10000),
            dict(key="B_time100/repeat0", status="ok", algorithm_seconds=.1, peak_rss_bytes=100),
            dict(key="B_time100/repeat1", status="ok", algorithm_seconds=.2, peak_rss_bytes=200),
            dict(key="B_time100/repeat2", status="timeout", algorithm_seconds=180, peak_rss_bytes=90000),
            dict(key="B_time100/counter", status="ok", algorithm_seconds=999, peak_rss_bytes=50000)]
    result = report.timing(rows, 3)
    assert result["algorithm_seconds"]["mean"] == pytest.approx(.15)
    assert result["algorithm_seconds"]["std"] == pytest.approx(.07071067811865475)
    assert result["peak_rss_bytes"]["max"] == 200
    assert result["successful_repeats"] == 2 and result["attempted_repeats"] == 3
    assert result["status"] == "partial" and result["statuses"]["timeout"] == 1


@pytest.mark.parametrize("rows, expected", [
    ([], "not_run"),
    ([dict(key="X/warmup", status="timeout")], "timeout"),
    ([dict(key="X/warmup", status="ok", algorithm_seconds=1)], "incomplete"),
    ([dict(key="X/repeat0", status="ok", algorithm_seconds=1)], "incomplete"),
    ([dict(key=f"X/repeat{n}", status="ok", algorithm_seconds=1) for n in range(3)], "ok"),
])
def test_timing_status_distinguishes_not_run_failure_and_completion(rows, expected):
    assert report.timing(rows, 3)["status"] == expected


def test_generation_failure_is_not_an_empty_success(run_dir_factory):
    run = report.Run(run_dir_factory([dict(key="B_time100/generation", status="memory_limit")]))
    result = run.timed("B_time100")
    assert result["status"] == "generation_memory_limit"
    assert result["algorithm_seconds"]["mean"] is None
    assert result["successful_repeats"] == 0


def test_hash_describes_parsed_bytes_despite_atomic_source_change(run_dir_factory, monkeypatch):
    directory = run_dir_factory([dict(key="B_time100/generation", status="timeout")])
    path = directory / "records.json"
    original_bytes = path.read_bytes()
    original_read = Path.read_bytes

    def read_then_replace(current):
        raw = original_read(current)
        if current == path:
            current.write_text("[]", encoding="utf-8")
        return raw

    monkeypatch.setattr(Path, "read_bytes", read_then_replace)
    run = report.Run(directory)
    assert run.records[0]["status"] == "timeout"
    assert run.sources[str(path)] == hashlib.sha256(original_bytes).hexdigest()
    assert path.read_text() == "[]"
    assert run.metadata == {"datasets": []}
    assert str(directory / "metadata.json") in run.sources


def test_duplicate_trial_keys_are_rejected(run_dir_factory):
    row = dict(key="B_time100/repeat0", status="ok", algorithm_seconds=1)
    with pytest.raises(ValueError, match="duplicate trial keys"):
        report.Run(run_dir_factory([row, row]))


def test_best_metrics_use_different_settings_and_exclude_failed_seed(run_dir_factory, reference_factory):
    trials = [baseline(0, .3, .9), baseline(1, .8, .2)]
    reference = reference_factory()
    records = [reference, dict(key="A1_seed55/reference", status="timeout"), *trials]
    run = report.Run(run_dir_factory(records, best=winners(trials)))
    result = report.summarize_accuracy(run)
    aggregate = result["aggregates"][0]
    assert aggregate["pattern_f1"]["mean"] == .8
    assert aggregate["region_jaccard"]["mean"] == .9
    assert aggregate["pattern_f1"]["n"] == 1 and aggregate["expected_conditions"] == 2
    assert aggregate["pattern_f1"]["std"] is None
    assert aggregate["pattern_precision"]["mean"] is None and aggregate["pattern_precision"]["n"] == 0
    assert aggregate["pattern_recall"]["mean"] is None and aggregate["pattern_recall"]["n"] == 0
    case = result["cases"][0]
    assert case["truth_pattern_length_histogram"] == {1: 1, 2: 1}
    assert case["truth_multi_item_patterns"] == 1
    assert run.sources[reference["job"]["output"]] == report.digest(reference["job"]["output"])
    failed = next(row for row in result["cases"] if row["id"] == "A1_seed55")
    assert failed["truth_pattern_length_histogram"] is None


def test_precision_and_recall_use_f1_winner_not_their_individual_maxima(run_dir_factory, reference_factory):
    parameters = copy.deepcopy(PARAMETERS) + [dict(min_support_rate=.3, max_gap=100, min_duration=100)]
    trials = [baseline(0, 2 / 11, .9), baseline(1, 2 / 11, .2),
              dict(key="A1_seed42/LPFIM/grid002", status="ok", job=dict(params=parameters[2]),
                   pattern=dict(f1=.6), region=dict(mean_jaccard=.4))]
    # The best file intentionally stores F1 alone, while the underlying trial
    # rows have P/R; aggregation must read the selected source row itself.
    best = winners(trials, pattern_index=2)
    best["A1_seed42"]["LPFIM"].update(declared=3, attempted=3)
    for row, precision, recall in zip(trials, [1, .1, .6], [.1, 1, .6]):
        row["pattern"].update(precision=precision, recall=recall)
    config = dict(seeds=[42], repeats=3, grids_1d={"LPFIM": parameters}, grids_md={})
    reference = reference_factory(patterns=tuple((item,) for item in range(10)))
    run = report.Run(run_dir_factory([reference, *trials], best=best, config=config))
    result = report.summarize_accuracy(run)
    aggregate = result["aggregates"][0]
    assert aggregate["pattern_f1"]["mean"] == .6
    assert aggregate["pattern_precision"]["mean"] == .6
    assert aggregate["pattern_recall"]["mean"] == .6
    assert aggregate["pattern_precision"]["n"] == aggregate["pattern_recall"]["n"] == 1
    assert result["cases"][0]["methods"]["LPFIM"]["pattern"]["key"].endswith("grid002")


def test_precision_recall_in_best_file_must_match_selected_trial(run_dir_factory, reference_factory):
    trials = [baseline(0, .3, .9), baseline(1, .8, .2)]
    trials[1]["pattern"].update(precision=.8, recall=.8)
    best = winners(trials)
    best["A1_seed42"]["LPFIM"]["pattern"]["precision"] = 1
    with pytest.raises(ValueError, match="precision differs from records"):
        report.summarize_accuracy(report.Run(run_dir_factory([reference_factory(), *trials], best=best)))


def test_gt_file_count_must_match_measurement(run_dir_factory, reference_factory):
    reference = reference_factory()
    reference["patterns"] = 40
    with pytest.raises(ValueError, match="GT pattern count differs"):
        report.summarize_accuracy(report.Run(run_dir_factory([reference])))


@pytest.mark.parametrize("winner, accepted", [(0, True), (1, False)])
def test_ties_choose_first_declared_grid_not_record_order(run_dir_factory, reference_factory, winner, accepted):
    trials = [baseline(0, .8, .9), baseline(1, .8, .2)]
    run = report.Run(run_dir_factory([reference_factory(), *reversed(trials)],
                                    best=winners(trials, pattern_index=winner)))
    if accepted:
        assert report.summarize_accuracy(run)["aggregates"][0]["pattern_f1"]["mean"] == .8
    else:
        with pytest.raises(ValueError, match="maximum/tie rule"):
            report.summarize_accuracy(run)


@pytest.mark.parametrize("corruption, message", [
    ("parameters", "parameters differ"), ("score", "score differs"),
    ("failed_trial", "not successful"), ("nonmaximal", "maximum/tie rule"),
    ("declared", "parameter count changed"),
])
def test_invalid_selected_trial_is_rejected(run_dir_factory, reference_factory, corruption, message):
    trials = [baseline(0, .3, .9), baseline(1, .8, .2)]
    best = winners(trials)
    selected = best["A1_seed42"]["LPFIM"]
    if corruption == "parameters":
        selected["pattern"]["params"]["max_gap"] = 999
    elif corruption == "score":
        selected["pattern"]["f1"] = 1
    elif corruption == "failed_trial":
        trials[1]["status"] = "timeout"
    elif corruption == "nonmaximal":
        best = winners(trials, pattern_index=0)
    else:
        selected["declared"] = 3
    with pytest.raises(ValueError, match=message):
        report.summarize_accuracy(report.Run(run_dir_factory([reference_factory(), *trials], best=best)))


def test_empty_gt_has_valid_pattern_score_but_no_region_average(run_dir_factory, reference_factory):
    trials = [baseline(0, 1, None), baseline(1, 0, None)]
    run = report.Run(run_dir_factory([reference_factory(patterns=()), *trials],
                                    best=winners(trials, pattern_index=0, region_index=None)))
    result = report.summarize_accuracy(run)
    aggregate = result["aggregates"][0]
    assert aggregate["empty_truth_conditions"] == 1
    assert aggregate["pattern_f1"]["mean"] == 1
    assert aggregate["region_jaccard"]["mean"] is None and aggregate["region_jaccard"]["n"] == 0
    assert result["cases"][0]["truth_multi_item_patterns"] == 0


@pytest.mark.parametrize("value, text", [(None, "--"), (0, "0.000"), (2.3e-11, "2.30e-11"), (-.00001, "-1.00e-05")])
def test_display_distinguishes_missing_zero_and_tiny_nonzero(value, text):
    assert report.number(value) == text


def test_mean_sd_preserves_small_values_and_one_sample_uncertainty():
    assert report.mean_sd(report.stats([1e-11, 2e-11, 3e-11])) == "2.00e-11 (1.00e-11)"
    assert report.mean_sd(report.stats([.5])) == "0.500 (--)"
    assert report.stats([None])["mean"] is None


def test_counter_build_is_separate_from_speed_measurement(run_dir_factory):
    records = []
    for variant, elapsed, count in [("Naive", [3, 6, 9], 1000), ("Full", [1, 2, 3], 10)]:
        records += [dict(key=f"C/{variant}/repeat{n}", status="ok", elapsed_ms=value,
                         window_evaluations=None, exact_match=True) for n, value in enumerate(elapsed)]
        records.append(dict(key=f"C/{variant}/counter", status="ok", elapsed_ms=9999,
                            window_evaluations=count, exact_match=True))
    full = report.summarize_ablation(report.Run(run_dir_factory(records)))[-1]
    assert full["algorithm_seconds"]["mean"] == pytest.approx(.002)
    assert full["speedup_vs_naive"] == pytest.approx(3)
    assert full["evaluation_reduction_fraction"] == pytest.approx(.99)


@pytest.mark.parametrize("label", ["warmup", "repeat0"])
def test_instrumented_timing_build_is_rejected(run_dir_factory, label):
    row = dict(key=f"C/Full/{label}", status="ok", elapsed_ms=1, window_evaluations=0)
    with pytest.raises(ValueError, match="window-metrics enabled"):
        report.summarize_ablation(report.Run(run_dir_factory([row])))


@pytest.mark.parametrize("count", [None, -1, 1.5, True, "100"])
def test_invalid_counter_type_is_rejected(run_dir_factory, count):
    row = dict(key="C/Full/counter", status="ok", window_evaluations=count)
    with pytest.raises(ValueError, match="nonnegative integer"):
        report.summarize_ablation(report.Run(run_dir_factory([row])))


@pytest.mark.parametrize("status", ["timeout", "memory_limit", "error", "invalid_output"])
def test_failed_real_output_and_successful_warmup_are_never_counted(run_dir_factory, tmp_path, status):
    partial = tmp_path / "output.partial.jsonl"
    partial.write_text("not valid JSON; this partial output must never be opened", encoding="utf-8")
    rows = [dict(key="E_mock/warmup", status="ok", algorithm_seconds=1, job=dict(output=str(partial))),
            dict(key="E_mock/repeat0", status=status, job=dict(output=str(partial)))]
    run = report.Run(run_dir_factory(rows, datasets=[dict(id="mock", name="Mock")]))
    result = report.summarize_real(run, 5)[0]
    assert result["output"] is None
    assert result["successful_repeats"] == 0


@pytest.fixture
def real_fixture(tmp_path):
    metadata = tmp_path / "source_meta.json"
    write_json(metadata, dict(crime_types={"A&B_1": 1, "B": 2, "C": 3}))
    dataset = dict(id="mock", name="Mock", metadata_path=str(metadata), metadata_sha256=report.digest(metadata))
    output = tmp_path / "real_output.jsonl"
    rows = [dict(pattern=pattern, spatial_start=[0, 9], start=n, end=n + 2)
            for n, pattern in enumerate([[1], [1], [1], [1, 2], [1, 2], [1, 3], [1, 3]])]
    output.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    record = dict(key="E_mock/repeat0", status="ok", algorithm_seconds=.1, intervals=len(rows),
                  job=dict(output=str(output), spans=[2, 1, 1], threshold=2))
    return dataset, record, metadata


def test_real_counts_and_visual_pattern_prefer_multi_item_over_more_frequent_singleton(run_dir_factory, real_fixture):
    dataset, record, _ = real_fixture
    run = report.Run(run_dir_factory([record], datasets=[dataset]))
    result = report.summarize_real(run, 5)[0]["output"]
    assert result["patterns"] == 3 and result["intervals"] == 7
    assert result["top_patterns"][0]["pattern"] == [1]
    assert result["visualization"]["pattern"] == [1, 2]
    assert result["visualization"]["item_names"] == ["A&B_1", "B"]
    assert result["visualization"]["eliminated_axis_indices"] == [2]
    assert result["sha256"] == report.digest(record["job"]["output"])


def test_real_output_count_mismatch_is_rejected(run_dir_factory, real_fixture):
    dataset, record, _ = real_fixture
    record["intervals"] = 8
    with pytest.raises(ValueError, match="interval count differs"):
        report.summarize_real(report.Run(run_dir_factory([record], datasets=[dataset])), 5)


def test_changed_item_name_metadata_is_rejected(run_dir_factory, real_fixture):
    dataset, record, metadata = real_fixture
    metadata.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Metadata changed"):
        report.summarize_real(report.Run(run_dir_factory([record], datasets=[dataset])), 5)


@pytest.fixture(params=["apriori_window/target/release/thesis_worker",
                        "apriori_window_md/target/release/thesis_worker"])
def real_followup_fixture(run_dir_factory, real_fixture, request):
    from experiments.thesis.config import CONFIG

    dataset, record, _ = real_fixture
    record['job'].update(input_sha256='same-input', mode='batch', delta=None)
    original_config = copy.deepcopy(CONFIG)
    base_record = dict(record, algorithm_seconds=100)
    base = run_dir_factory([dict(key='B_time100/repeat0', status='ok', algorithm_seconds=7), base_record],
                           datasets=[dataset], config=original_config)
    replacement = run_dir_factory([record], datasets=[dataset],
                                  config=dict(original_config, real_timeout_seconds=86400))
    environment = dict(platform='test platform', hardware=['test CPU', 'test RAM'], rust='test rust',
                       binary_sha256={request.param: 'same-binary'})
    for directory in (base, replacement):
        write_json(directory / 'environment.json', environment)
    return base, replacement


def test_real_followup_replaces_all_old_e_trials_and_preserves_provenance(real_followup_fixture, tmp_path):
    base, replacement = real_followup_fixture
    before = (base / 'records.json').read_bytes()
    result, records = report.build_report(base, real_run_dir=replacement)
    assert result['E'][0]['algorithm_seconds']['mean'] == .1
    assert next(row for row in records if row['key'] == 'B_time100/repeat0')['algorithm_seconds'] == 7
    assert sum(row['key'].startswith('E_') for row in records) == 1
    assert result['run_id'] == replacement.name
    assert result['stage_run_directories']['A'] == str(base)
    assert result['stage_run_directories']['E'] == str(replacement)
    assert result['real_followup']['config']['real_timeout_seconds'] == 86400
    assert (base / 'records.json').read_bytes() == before
    registry = tmp_path / 'combined.csv'
    report.upsert_registry(registry, result, tmp_path)
    with registry.open() as stream:
        rows = {row['stage']: row for row in csv.DictReader(stream)}
    assert rows['E']['records_sha256'] == report.digest(replacement / 'records.json')
    assert rows['A']['records_sha256'] == report.digest(base / 'records.json')


def test_failed_rerun_is_not_backfilled_with_successful_old_e(real_followup_fixture):
    base, replacement = real_followup_fixture
    rows = json.loads((replacement / 'records.json').read_text())
    rows[0]['status'] = 'timeout'
    rows[0]['job']['output'] = 'missing-partial-output-must-not-be-read'
    write_json(replacement / 'records.json', rows)
    result, _ = report.build_report(base, real_run_dir=replacement)
    assert result['E'][0]['status'] == 'timeout'
    assert result['E'][0]['output'] is None
    assert result['E'][0]['algorithm_seconds']['n'] == 0


def test_lowered_live_timeout_preserves_actual_elapsed_and_policy_history(real_followup_fixture):
    base, replacement = real_followup_fixture
    path = replacement / 'records.json'
    rows = json.loads(path.read_text())
    rows[0].update(status='timeout', wall_seconds=83000, timeout_seconds=3600,
                   original_timeout_seconds=86400, timeout_policy_changed_during_trial=True,
                   reason='User lowered the cap while the trial was already overdue.', error_tail='')
    rows[0]['job']['output'] = 'incomplete-output-must-not-be-read'
    write_json(path, rows)
    changes = [dict(old_real_timeout_seconds=86400, new_real_timeout_seconds=3600)]
    write_json(replacement / 'resource_policy_changes.json', changes)
    result, _ = report.build_report(base, real_run_dir=replacement)
    assert result['real_followup']['resource_policy_changes'] == changes
    assert str(replacement / 'resource_policy_changes.json') in result['source_sha256']
    failure = result['E'][0]['failures'][0]
    assert failure['wall_seconds'] == 83000
    assert failure['original_timeout_seconds'] == 86400
    assert failure['error_tail'] == rows[0]['reason']
    assert result['E'][0]['algorithm_seconds']['n'] == 0
    _, prose = report.real_result_text(result)
    assert '83,000.00秒' in prose
    assert '上限変更前の実行を含む' in prose


@pytest.mark.parametrize('change', ['input', 'threshold', 'binary', 'repeats', 'metadata', 'missing'])
def test_real_followup_rejects_incompatible_or_missing_trials(real_followup_fixture, change):
    base, replacement = real_followup_fixture
    if change in ['input', 'threshold', 'missing']:
        path = replacement / 'records.json'
        rows = json.loads(path.read_text())
        if change == 'missing':
            rows = []
        else:
            rows[0]['job']['input_sha256' if change == 'input' else 'threshold'] = 'different'
        write_json(path, rows)
    else:
        path = replacement / {'binary': 'environment.json', 'repeats': 'config.json', 'metadata': 'metadata.json'}[change]
        data = json.loads(path.read_text())
        if change == 'binary':
            data['binary_sha256'][next(iter(data['binary_sha256']))] = 'different'
        elif change == 'repeats':
            data['repeats'] = 5
        else:
            data['datasets'][0]['name'] = 'different'
        write_json(path, data)
    with pytest.raises(ValueError, match='real rerun'):
        report.build_report(base, real_run_dir=replacement)


@pytest.mark.parametrize("spatial_span", [0, 2])
def test_projection_is_exact_closed_cell_union_without_other_axis_or_observation_clipping(spatial_span):
    rows = [dict(pattern=[1, 2], spatial_start=[3, 99], start=5, end=9),
            dict(pattern=[1, 2], spatial_start=[3, 0], start=8, end=12),
            dict(pattern=[1, 2], spatial_start=[3, 10], start=20, end=20),
            dict(pattern=[1], spatial_start=[0, 0], start=0, end=100)]
    result = report.project_rows(rows, [1, 2], spatial_span)
    assert result["source_components"] == 3
    expected = {(t, x) for row in rows if row["pattern"] == [1, 2]
                for t in range(row["start"], row["end"] + 1)
                for x in range(row["spatial_start"][0], row["spatial_start"][0] + spatial_span + 1)}
    actual = {(t, x) for a, b, c, d in result["rectangles"] for t in range(a, b) for x in range(c, d)}
    assert actual == expected
    assert (20, 3 + spatial_span) in actual and (13, 3) not in actual


def test_adjacent_projected_cells_merge_without_changing_original_component_count():
    rows = [dict(pattern=[1, 2], spatial_start=[0], start=2, end=4),
            dict(pattern=[1, 2], spatial_start=[0], start=5, end=7)]
    result = report.project_rows(rows, [1, 2], 0)
    assert result == dict(rectangles=[(2, 8, 0, 1)], source_components=2)


def test_short_parameter_order_and_tex_escaping():
    assert report.short_params("LPPM", dict(params=dict(max_period=10, min_duration=50, max_spill=5))) == "(10, 50, 5)"
    assert report.short_params("MZoom", dict(params=dict(density_measure="ari", top_k=3, _compact_output=True))) == "(ari, 3)"
    assert report.tex("A&B_1") == r"A\&B\_1"


def test_registry_upsert_preserves_unrelated_rows_and_does_not_duplicate(run_dir_factory, tmp_path):
    directory = run_dir_factory()
    result, _ = report.build_report(directory)
    registry = tmp_path / "registry.csv"
    registry.write_text("run_id,stage,memo\nother-run,A,preserve me\n", encoding="utf-8")
    report.upsert_registry(registry, result, tmp_path)
    report.upsert_registry(registry, result, tmp_path)
    with registry.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 6
    assert rows[0]["memo"] == "preserve me"
    assert len({(row["run_id"], row["stage"]) for row in rows}) == 6
    assert all(row["status"] == "not_run" for row in rows[1:])


def test_cli_writes_reviewable_artifacts_without_loading_plot_dependencies(run_dir_factory, tmp_path, monkeypatch):
    directory = run_dir_factory()
    destination, paper = tmp_path / "reports", tmp_path / "paper"
    registry = tmp_path / "registry.csv"
    monkeypatch.setattr(report, "make_figures", lambda *args: pytest.fail("--no-figures must not call plotting"))
    monkeypatch.setattr("sys.argv", ["report", "--run-dir", str(directory), "--report-dir", str(destination),
                                    "--paper-dir", str(paper), "--registry", str(registry), "--no-figures"])
    report.main()
    payload = json.loads((destination / "report.json").read_text())
    assert payload["run_id"] == directory.name
    assert (destination / "trials.json").exists()
    assert (destination / "accuracy_parameters.json").exists()
    for name in ["A", "B", "C", "D", "E", "A_params", "E_patterns", "E_summary", "E_text"]:
        path = paper / "table" / f"thesis_results_{name}.tex"
        assert path.exists()
        assert payload["artifacts"][str(path.resolve())] == report.digest(path)
    assert not (paper / "images").exists()


def test_colocation_reports_the_actual_min_pi_parameter():
    selected = dict(params=dict(min_pi=.3, radius=1, _compact_output=True))
    assert report.short_params("Colocation", selected) == "0.3"


def test_generated_real_prose_does_not_treat_a_timeout_as_completed_mining(run_dir_factory, real_fixture):
    dataset, record, _ = real_fixture
    failed = dict(record, key='E_fixture/warmup', status='timeout', wall_seconds=86400,
                  algorithm_seconds=999, timeout_seconds=86400)
    failed['job'] = dict(record['job'], output='must-not-read')
    dataset = dict(dataset, id='fixture')
    directory = run_dir_factory([failed], datasets=[dataset])
    result, _ = report.build_report(directory)
    macros, prose = report.real_result_text(result)
    assert '1データ中0データ' in macros
    assert '時間上限1件' in macros
    assert '86,400.00秒' in prose
    assert '平均採掘時間' not in prose
    assert '999' not in prose


def test_real_summary_and_histogram_come_from_successful_output(run_dir_factory, real_fixture):
    dataset, record, _ = real_fixture
    config = dict(seeds=[42, 55], repeats=1, grids_1d={'LPFIM': PARAMETERS}, grids_md={})
    directory = run_dir_factory([record], datasets=[dataset], config=config)
    result, _ = report.build_report(directory)
    macros, prose = report.real_result_text(result)
    assert '1データ中1データ' in macros
    assert str(result['E'][0]['output']['patterns']) + 'パターン' in macros
    assert '平均採掘時間' in prose
    assert result['E'][0]['output']['pattern_length_histogram']


def test_report_waits_through_queue_and_running_stage(tmp_path, monkeypatch):
    write_json(tmp_path / 'queue.json', dict(status='waiting'))
    transitions = iter(['running', 'finished'])

    def advance(seconds):
        assert seconds == 10
        write_json(tmp_path / 'stages.json', {'E': {'status': next(transitions)}})

    monkeypatch.setattr(report.time, 'sleep', advance)
    report.wait_for_completion(tmp_path)


@pytest.mark.parametrize('state', [{}, {'E': {'status': 'interrupted'}}])
def test_report_wait_rejects_interrupted_or_invalid_run(tmp_path, state):
    write_json(tmp_path / 'stages.json', state)
    with pytest.raises(ValueError, match='interrupted or has invalid'):
        report.wait_for_completion(tmp_path)


def test_report_wait_rejects_failed_start_after_queue_release(tmp_path):
    write_json(tmp_path / 'queue.json', dict(status='released', released_at='2000-01-01T00:00:00+00:00'))
    with pytest.raises(ValueError, match='did not start'):
        report.wait_for_completion(tmp_path)


@pytest.mark.parametrize('log,ok', [('Output written on main.pdf', True),
                                  (r'Overfull \hbox (20pt too wide)', False),
                                  ("LaTeX Warning: Citation `missing' on page 1 undefined", False)])
def test_paper_build_records_failed_reference_or_layout_checks(tmp_path, monkeypatch, log, ok):
    from types import SimpleNamespace
    paper, destination = tmp_path / 'paper', tmp_path / 'report'
    (paper / 'out').mkdir(parents=True)
    destination.mkdir()
    (paper / 'out/main.pdf').write_bytes(b'%PDF-test')
    (paper / 'out/main.log').write_text(log)
    monkeypatch.setattr(report.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(returncode=0))
    if ok:
        report.build_paper(paper, destination)
    else:
        with pytest.raises(RuntimeError, match='validation failed'):
            report.build_paper(paper, destination)
    validation = json.loads((destination / 'paper_validation.json').read_text())
    assert validation['status'] == ('ok' if ok else 'error')
    assert validation['pdf_sha256'] == report.digest(paper / 'out/main.pdf')
