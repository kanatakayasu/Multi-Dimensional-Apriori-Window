"""Audit saved EX-1 outputs, integer evidence, F1 selection, and provenance."""
import argparse
import csv
from datetime import datetime, timezone
from fractions import Fraction
import gzip
import json
from pathlib import Path
import shutil
import statistics

from experiments.iccde.common import ROOT
from experiments.iccde.f1_grid import pattern_set, score
from experiments.thesis.runtime import digest, write_json


def evidence_points(path, family):
    """Derive thresholds from raw integer counts, without the mining query index."""
    with gzip.open(path, 'rt') as f:
        rows = json.load(f)
    result = {}
    for row in rows:
        points = []
        for w in row['windows']:
            assert w['denominator'] == w['end'] - w['start'] + 1
            support = Fraction(w['count'], w['denominator'])
            confidence = Fraction(w['count'], w['antecedent_count'])
            assert support == Fraction(w['support'])
            assert confidence == Fraction(w['confidence'])
            if family == 'G-LSP':
                candidate = Fraction(w['candidate_count'], w['end']-w['candidate_start']+1)
                assert candidate == Fraction(w['candidate_support'])
                support = min(support, candidate)
                assert support == Fraction(w['threshold_support'])
            else:
                support = min(support, Fraction(w['antecedent_count'], w['denominator']),
                              Fraction(w['consequent_count'], w['denominator']))
            points.append((support, confidence))
        result[(tuple(row['left']), tuple(row['right']))] = points
    return result


def audit(run_id):
    if Path(run_id).name != run_id or not run_id.startswith('iccde-'):
        raise ValueError('Invalid run ID')
    folder = ROOT / 'runs' / run_id
    target = ROOT / 'experiments/reports' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text())
    report = json.loads((folder / 'report.json').read_text())
    assert manifest['finished_at'] and report['all_procedure_grids_complete']
    cfg = manifest['config']
    previous = ROOT / 'runs' / cfg['source_input_run']
    for rel, sha in (manifest['sources'] | manifest['additional_sources']).items():
        assert digest(folder / 'source' / rel) == sha, rel
    assert digest(folder / 'worker') == manifest['binary_sha256']
    assert digest(folder / 'records.jsonl') == manifest['records_sha256']
    with (folder / 'records.jsonl').open() as f:
        assert [json.loads(line) for line in f] == report['results']
    comparisons = trials = 0
    for case in manifest['cases']:
        path = folder / case['name']
        for name, sha in case['files'].items():
            assert digest(path / name) == sha, (case['name'], name)
        for name in ['input.json', 'ground-truth.json']:
            assert (path / name).read_bytes() == (previous / case['name'] / name).read_bytes()
        expected = json.loads((path / 'ground-truth.json').read_text())
        gt = pattern_set(expected)
        variants = json.loads((path / 'proposed-output.json').read_text())['variants']
        assert variants and all(output == expected for output in variants.values())
        comparisons += len(variants)
        rows = [r for r in report['results'] if r['case'] == case['name']]
        assert len(rows) == 1 + len(cfg['ssp_modes']) + len(cfg['glsp_modes'])
        for result in rows:
            if result['method'] == 'Lagged Apriori-Window':
                assert all(result[k] == v for k, v in score(gt, gt).items())
                continue
            family = result['method'].split('-paper-procedure/')[0]
            slug = result['method'].replace('/', '-')
            with gzip.open(path / f'{slug}.grid.jsonl.gz', 'rt') as f:
                grid = [json.loads(line) for line in f]
            assert len(grid) == result['grid_trials']
            cache = {}
            for idx, row in enumerate(grid):
                assert idx == row['grid_index']
                assert row['raw_sha256'] == case['files'][row['raw_path']]
                if row['raw_path'] not in cache:
                    cache[row['raw_path']] = evidence_points(path / row['raw_path'], family)
                p = row['parameters']
                support, confidence = Fraction(p['local_support']), Fraction(p['confidence'])
                selected = {pattern for pattern, points in cache[row['raw_path']].items()
                            if any(s >= support and c >= confidence for s, c in points)}
                assert selected == pattern_set(row['predicted'])
                assert all(row[k] == v for k, v in score(selected, gt).items())
            best = max(grid, key=lambda r: Fraction(r['f1_exact']))
            assert best == json.loads((path / f'{slug}.best.json').read_text())
            assert result['best_grid_index'] == best['grid_index']
            assert result['best_parameters'] == best['parameters']
            assert all(result[k] == best[k] for k in score(set(), set()))
            assert result['tie_indices'] == [r['grid_index'] for r in grid
                                             if r['f1_exact'] == best['f1_exact']]
            trials += len(grid)
        print(f'Audited {case["name"]}', flush=True)
    n = len(cfg['profiles']) * len(cfg['lag_ranges']) * len(cfg['seeds'])
    count = n * len(cfg['local_support_grid']) * len(cfg['confidence_grid']) * (
        len(cfg['minwin_grid']) * len(cfg['ssp_modes']) + len(cfg['glsp_modes']))
    assert len(manifest['cases']) == report['cases'] == n
    assert trials == report['grid_trials'] == count
    result = dict(checked_at=datetime.now(timezone.utc).isoformat(), cases=n, grid_trials=trials,
                  proposed_complete_output_comparisons=comparisons, exact_mismatches=0,
                  all_frozen_hashes_verified=True, inputs_and_ground_truth_byte_identical=True,
                  all_predictions_verified_from_integer_evidence=True,
                  all_f1_best_settings_and_ties_verified=True, author_code_verified=False,
                  audit_source_sha256=digest(Path(__file__)))
    shutil.copy2(__file__, folder / 'audit-source.py')
    write_json(folder / 'audit.json', result)
    shutil.copy2(folder / 'audit.json', target / 'audit.json')
    lines = ['# EX-1 paper-procedure reconstruction results', '',
             'Self-written Python procedures with declared assumptions, not verified author code.', '',
             f'- {n} fixed inputs; {trials:,} grid configurations; {comparisons} complete proposed-output checks.',
             '- Pattern F1 is maximized per input within the fixed grid, then averaged.',
             '- Counting interpretations are reported separately; none is selected using F1.',
             '- No external runtime comparison. LP-tree optimization is not reproduced.', '',
             '| Procedure / interpretation | Mean F1 | Min | Max |', '|---|---:|---:|---:|']
    for method in dict.fromkeys(r['method'] for r in report['results']):
        values = [r['f1'] for r in report['results'] if r['method'] == method]
        lines.append(f'| {method} | {statistics.mean(values):.6f} | {min(values):.6f} | {max(values):.6f} |')
    lines += ['', 'SSPMTW uses forward window extension with explicit pseudocode repairs.',
              'G-LSP uses whole-basket symbols, candidate B-periods and backward extension.',
              'Low G-LSP F1 includes this representation difference; it is not evidence of runtime inferiority.',
              'The earlier all-interval definition reference remains a separate result.',
              'EX-1 numerical results have not been inserted into the manuscript.', '',
              'Protocol: `paper/ICCDE2027/doc/ex1_reimplementation.md`.', '']
    (target / 'summary.md').write_text('\n'.join(lines))
    registry = ROOT / 'experiments/registry/experiments.csv'
    with registry.open(newline='') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = [r for r in reader if r['run_id'] != run_id]
    rows.append(dict(run_id=run_id, stage='EX-1-paper-procedure', status='completed',
        expected_conditions=n, completed_conditions=n, failed_conditions=0, pending_conditions=0,
        successful_records=len(report['results']), timeout_records=0, memory_limit_records=0,
        unavailable_records=0, error_records=0, invalid_output_records=0,
        report_path=str((target / 'report.json').relative_to(ROOT)),
        records_sha256=manifest['records_sha256'], updated_at_utc=result['checked_at'],
        source_run_dir=f'runs/{run_id}'))
    with registry.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    audit(parser.parse_args().run_id)
