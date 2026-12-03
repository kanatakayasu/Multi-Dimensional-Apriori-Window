"""EX-1 output structures: native POERMH and a labelled CP-growth definition check."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

from apriori_window_pair.python.common import RangeParameters
from apriori_window_pair.python.reference import mine as reference
from experiments.iccde.common import ROOT, publish_metadata
from experiments.thesis.runtime import digest, write_json

SOURCE = ROOT / 'runs/iccde-poermh-source-20261130'
JAVA = Path('/opt/homebrew/opt/openjdk/bin/java')


def cases():
    yield 'concentrated', [[1], [2], [1], [2], [], [], [], []], (2, 2, 1, 1), [1], [2]
    yield 'dispersed', [[1], [2], [], [], [], [], [1], [2]], (2, 2, 1, 1), [1], [2]
    yield 'two-bursts', [[1], [2], [1], [2], [], [], [], [], [1], [2], [1], [2]], (2, 2, 1, 1), [1], [2]
    yield 'shared-consequent', [[1], [1], [1], [2]], (2, 3, 1, 3), [1], [2]
    yield 'lag-exceeds-window', [[1], [1], [], [], [2]], (1, 2, 3, 4), [1], [2]
    yield 'simultaneous-sides', [[1, 3], [2, 4], [1, 3], [2, 4], [], [], [], []], (2, 2, 1, 1), [1, 3], [2, 4]
    yield 'periodic-but-not-dense', [[1], [2]] * 4, (2, 3, 1, 1), [1], [2]


def periodic_intervals(times, per=2, min_ps=2, min_rec=1):
    """Paper definitions 6--11, for one supplied pattern; NOT the CP-growth miner."""
    groups = []
    for t in times:
        if not groups or t - groups[-1][-1] > per:
            groups.append([t])
        else:
            groups[-1].append(t)
    intervals = [dict(interval=[g[0], g[-1]], periodic_support=len(g)) for g in groups if len(g) >= min_ps]
    return intervals if len(intervals) >= min_rec else []


def run(run_id):
    if Path(run_id).name != run_id or not run_id.startswith('iccde-'):
        raise ValueError('invalid run id')
    folder = ROOT / 'runs' / run_id
    folder.mkdir(parents=True, exist_ok=False)
    classes = folder / 'classes'
    classes.mkdir()
    wrapper = ROOT / 'experiments/iccde/java/PoermhNative.java'
    expected = json.loads((ROOT / 'paper/ICCDE2027/research/poermh_source.json').read_text())
    assert digest(SOURCE / 'spmf.zip') == expected['archive_sha256']
    subprocess.run([JAVA.with_name('javac'), '-d', classes, '-sourcepath', SOURCE / 'source', wrapper], check=True)
    native_sources = {}
    with zipfile.ZipFile(SOURCE / 'spmf.zip') as archive:
        for cls in classes.rglob('*.class'):
            rel = cls.relative_to(classes)
            java_rel = rel.parent / (rel.stem.split('$')[0] + '.java')
            source = SOURCE / 'source' / java_rel
            if source.exists():
                assert source.read_bytes() == archive.read(str(java_rel))
                target = folder / 'native_source' / java_rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                native_sources[str(java_rel)] = digest(source)
    shutil.copy2(wrapper, folder / wrapper.name)
    shutil.copy2(__file__, folder / 'native_outputs.py')
    manifest = dict(run_id=run_id, created_at=datetime.now(timezone.utc).isoformat(),
        support_semantics='antecedent-window-v2', external_runtime_comparison=False,
        original_archive_sha256=expected['archive_sha256'], native_sources=native_sources,
        wrapper_sha256=digest(wrapper), runner_sha256=digest(__file__),
        java_version=subprocess.run([JAVA, '-version'], capture_output=True, text=True, check=True).stderr,
        classes={str(p.relative_to(classes)):digest(p) for p in classes.rglob('*.class')},
        native_modifications='None. Calls runAlgorithm and writeRule2File; no role tags or localization.',
        mapping=dict(item_ids='unchanged', timestamps='explicit t+1; empty rows omitted, gaps preserved',
            x_span=1, y_span=1, min_support=1, min_confidence=1.0,
            winlen='g_max+1, because native consequent loop has strict upper bound',
            lag_lower_bound='Native lower lag is 1; cases with g_min>1 use a superset. Not an exact parameter equivalence.',
            native_sup_field='antecedent head count; #CONF is rule head count / antecedent head count'),
        cp_growth=dict(status='original-implementation-not-located',
            evidence='Publisher article, GitHub repository searches and the archived SPMF distribution checked.',
            comparison='Independent evaluation of paper definitions 6-11 for selected fixed-offset patterns, not native CP-growth output.',
            parameters=dict(per=2, minPS=2, minRec=1),
            doi='10.20965/jaciii.2019.p0402'))
    results = []
    for name, data, values, left, right in cases():
        case_dir = folder / name
        case_dir.mkdir()
        params = RangeParameters(*values)
        write_json(case_dir / 'input.json', dict(baskets=data, params=asdict(params), target=dict(left=left, right=right)))
        inp = case_dir / 'native-input.txt'
        inp.write_text(''.join(' '.join(map(str, b)) + f'|{t+1}\n' for t, b in enumerate(data) if b))
        out = case_dir / 'native-output.txt'
        cmd = [str(JAVA), '-XX:ActiveProcessorCount=1', '-cp', str(classes), 'PoermhNative',
               str(inp), str(out), '1', '1', '1', str(params.max_lag+1)]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        (case_dir / 'stdout.txt').write_text(proc.stdout)
        (case_dir / 'stderr.txt').write_text(proc.stderr)
        if proc.stderr.strip():
            raise RuntimeError(f'native algorithm reported an error: {case_dir}')
        raw = out.read_text()
        parsed = []
        for line in raw.splitlines():
            m = re.fullmatch(r'(.*?) ==> (.*?) #SUP: (\d+) #CONF: ([\d.]+)', line)
            if m:
                parsed.append(dict(left=list(map(int, m[1].split())), right=list(map(int, m[2].split())),
                                   antecedent_heads=int(m[3]), confidence=float(m[4])))
            elif line and not line.startswith('@'):
                raise ValueError(f'unparsed native output: {line}')
        oracle = reference(data, params)
        write_json(case_dir / 'proposed-complete-output.json', oracle)
        target = next((r for r in oracle if r['left'] == left and r['right'] == right), None)
        native_target = next((r for r in parsed if r['left'] == left and r['right'] == right), None)
        fixed = []
        for lag in range(params.min_lag, params.max_lag + 1):
            times = [t for t in range(len(data)-lag) if set(left) <= set(data[t]) and set(right) <= set(data[t+lag])]
            fixed.append(dict(lag=lag, antecedent_times=times, periodic_intervals=periodic_intervals(times)))
        results.append(dict(name=name, params=asdict(params), left=left, right=right,
            proposed_target=target, native_poermh_target=native_target,
            native_output_sha256=digest(out), native_rule_count=len(parsed),
            interval_jaccard=None, cp_definition_check=fixed, command=cmd))
    assert results[0]['native_poermh_target'] == results[1]['native_poermh_target']
    assert results[0]['native_output_sha256'] == results[1]['native_output_sha256']
    assert results[0]['proposed_target'] is not None and results[1]['proposed_target'] is None
    assert len(results[2]['proposed_target']['dense_start_ranges']) == 2
    assert results[-1]['proposed_target'] is None and results[-1]['cp_definition_check'][0]['periodic_intervals']
    write_json(folder / 'manifest.json', manifest)
    write_json(folder / 'report.json', dict(run_id=run_id, status='completed-with-cp-native-unavailable', cases=results))
    target = publish_metadata(folder, ['manifest.json', 'report.json'])
    for name, *_ in cases():
        dest = target / name
        dest.mkdir(exist_ok=True)
        for filename in ('input.json', 'native-input.txt', 'native-output.txt', 'proposed-complete-output.json'):
            shutil.copy2(folder / name / filename, dest / filename)
    print(json.dumps(results, indent=2))


def validate_proposed(run_id):
    """Supplement the immutable native run with exact Rust checks on the same inputs."""
    folder = ROOT / 'runs' / run_id
    binary = ROOT / 'runs/iccde-v2-build/timing/release/iccde_worker'
    frozen = folder / 'proposed-worker'
    if frozen.exists():
        raise FileExistsError('proposed validation already started; preserve its artifacts')
    shutil.copy2(binary, frozen)
    shutil.copy2(__file__, folder / 'proposed_validator.py')
    checks = []
    for name, *_ in cases():
        case = json.loads((folder / name / 'input.json').read_text())
        expected = json.loads((folder / name / 'proposed-complete-output.json').read_text())
        request = dict(baskets=case['baskets'], params=case['params'], skip_comparators=True)
        proc = subprocess.run([frozen, '--check'], input=json.dumps(request)+'\n',
                              capture_output=True, text=True, check=True, timeout=30)
        output = json.loads(proc.stdout)
        assert all(rows == expected for rows in output['variants'].values()), name
        write_json(folder / name / 'rust-output.json', output)
        checks.append(dict(case=name, variants=list(output['variants']), complete_output_equal=True,
                           rust_output_sha256=digest(folder / name / 'rust-output.json')))
    native = json.loads((folder / 'report.json').read_text())['cases']
    assert native[0]['native_output_sha256'] == native[1]['native_output_sha256']
    validation = dict(worker_sha256=digest(frozen), validator_sha256=digest(__file__),
                      concentrated_dispersed_native_files_identical=True,
                      checked_at=datetime.now(timezone.utc).isoformat(), checks=checks)
    write_json(folder / 'proposed_validation.json', validation)
    target = publish_metadata(folder, ['proposed_validation.json'])
    for name, *_ in cases():
        shutil.copy2(folder / name / 'rust-output.json', target / name / 'rust-output.json')
    structure_plot(target)
    print(json.dumps(validation, indent=2))


def structure_plot(target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    report = json.loads((target / 'report.json').read_text())
    fig, axes = plt.subplots(3, 1, figsize=(10, 5.6), layout='constrained')
    for ax, row in zip(axes, report['cases'][:3]):
        data = json.loads((target / row['name'] / 'input.json').read_text())['baskets']
        ax.scatter([i for i, b in enumerate(data) if 1 in b], [1]*sum(1 in b for b in data),
                   marker='o', color='#0072B2', label='A')
        ax.scatter([i for i, b in enumerate(data) if 2 in b], [.5]*sum(2 in b for b in data),
                   marker='^', color='#D55E00', label='B')
        pattern = row['proposed_target']
        if pattern:
            for a, b in pattern['dense_start_ranges']:
                ax.plot([a, b], [0, 0], color='#009E73', marker='s', linewidth=5)
            note = str(pattern['dense_start_ranges'])
        else:
            note = 'none'
        ax.set_yticks([0, .5, 1], ['Dense starts', 'B', 'A'])
        ax.set_xticks(range(12))
        ax.set_xlim(-.4, 15)
        ax.set_ylim(-.3, 1.45)
        native = row['native_poermh_target']
        ax.text(11.7, .7, f'POERMH: SUP={native["antecedent_heads"]}, CONF=1\nLocal intervals: not output', fontsize=9)
        ax.text(11.7, -.05, f'Dense starts: {note}', fontsize=9, color='#00734A')
        ax.set_title(row['name'], loc='left', fontsize=10)
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.grid(axis='x', alpha=.15)
    axes[-1].set_xlabel('Time (W=2, threshold=2, lag=1)')
    for extension in ('png', 'pdf'):
        fig.savefig(target / f'output_structures.{extension}', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--validate-proposed', action='store_true')
    args = parser.parse_args()
    (validate_proposed if args.validate_proposed else run)(args.run_id)
