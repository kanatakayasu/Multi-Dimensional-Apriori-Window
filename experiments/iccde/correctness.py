"""EX-1: exact comparison against direct enumeration of original windows."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import gzip
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import subprocess
import time

from apriori_window_pair.python.common import CooccurrenceParameters, RangeParameters
from apriori_window_pair.python.comparators import mine as comparator
from apriori_window_pair.python.range_prototype import mine as proposed
from apriori_window_pair.python.reference import mine as reference
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.thesis.runtime import digest, write_json


def cases(cfg):
    baskets = [[i for i in range(cfg['exhaustive_items']) if mask & (1 << i)]
               for mask in range(1 << cfg['exhaustive_items'])]
    for length in cfg['exhaustive_lengths']:
        for seq in product(baskets, repeat=length):
            for w, theta, (lo, hi) in product(cfg['window_spans'], cfg['thresholds'], cfg['lag_ranges']):
                yield 'exhaustive', list(seq), RangeParameters(w, theta, lo, hi)
    rng = random.Random(cfg['random_seed'])
    for index in range(cfg['random_sequences']):
        n = rng.choice([3, 4])
        length = rng.randrange(8, 31)
        prob = rng.choice([.25, .5, .75])
        data = [[i for i in range(n) if rng.random() < prob] for _ in range(length)]
        w = rng.randrange(0, length + 4)
        theta = rng.randrange(1, 5)
        lo = rng.randrange(0, 5)
        hi = lo if index % 4 == 0 else rng.randrange(lo, 13)
        yield 'random', data, RangeParameters(w, theta, lo, hi)
    named = [
        ('two-antecedents-not-four-pairs', [[0], [0], [1], [1]], (3, 2, 1, 3)),
        ('reject-four-pair-count', [[0], [0], [1], [1]], (3, 3, 1, 3)),
        ('one-consequent-three-antecedents', [[0], [0], [0], [1]], (3, 3, 1, 3)),
        ('no-false-joint-consequent', [[0], [1], [2]], (3, 1, 1, 3)),
        ('later-joint-witness', [[0], [1], [2], [1, 2]], (3, 1, 1, 3)),
        ('inclusive-lag-and-window-end', [[0], [], [1], [], [1]], (4, 1, 2, 4)),
        ('separate-starts-overlapping-coverage', [[0], [1], [], [], [0], [1]], (2, 1, 1, 1)),
        ('zero-span-duplicates-self-shared', [[0, 0, 1], [], [1, 1]], (0, 1, 0, 0)),
        ('empty-trailing-times', [[0], [1], [], [], []], (7, 1, 1, 7)),
        ('self-transition', [[0], [0], [0]], (2, 2, 1, 2)),
        ('shared-items', [[0, 1], [0, 2], [0, 1, 2]], (2, 1, 1, 2)),
        ('consequent-outside-window', [[0], [], [1]], (1, 1, 1, 9)),
        ('minimum-lag-exceeds-window', [[0], [0], [], [], [1]], (1, 2, 3, 4)),
        ('zero-window-positive-lag', [[0], [], [1]], (0, 1, 2, 2)),
        ('impossible-antecedent-threshold', [[0], [0], [], [], [1]], (1, 3, 3, 4)),
        ('fragmented-parent-ranges', [[0, 1], [0, 1], [], [2], [], [], [],
                                      [0, 1], [0, 1], [], [2]], (1, 2, 2, 3)),
        ('minimum-lag-outside-stream', [[0], [1]], (9, 1, 2, 9)),
        ('extreme-item-identifiers', [[-(1 << 63)], [(1 << 63) - 1]], (1, 1, 1, 1)),
    ]
    for name, data, params in named:
        yield name, data, RangeParameters(*params)


def hashed(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def difference(expected, actual, itemsets=False):
    def keyed(rows):
        return {(tuple(r['items']) if itemsets else (tuple(r['left']), tuple(r['right']))): r for r in rows}
    exp, act = keyed(expected), keyed(actual)
    common = exp.keys() & act.keys()
    return dict(missing_patterns=len(exp.keys() - act.keys()), extra_patterns=len(act.keys() - exp.keys()),
        start_component_mismatches=sum(exp[k]['dense_start_ranges'] != act[k]['dense_start_ranges'] for k in common),
        coverage_mismatches=sum(exp[k]['intervals'] != act[k]['intervals'] for k in common),
        complete_output_mismatches=int(expected != actual))


def collapse(rows):
    found = {}
    for row in rows:
        union = tuple(sorted(set(row['left']) | set(row['right'])))
        itemset = dict(items=list(union), dense_start_ranges=row['dense_start_ranges'], intervals=row['intervals'])
        if union in found and found[union] != itemset:
            raise AssertionError('lag-zero decompositions have different ranges')
        found[union] = itemset
    return [found[k] for k in sorted(found)]


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    folder, manifest = freeze(run_id, cfg, config_path)
    counts, comparisons, mismatches = Counter(), Counter(), Counter()
    zero_comparisons = 0
    started = time.monotonic()
    with (folder / 'worker.stderr').open('w') as stderr, gzip.open(folder / 'cases.jsonl.gz', 'wt') as log:
        proc = subprocess.Popen([folder / 'worker', '--check'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=stderr, text=True, bufsize=1, env=os.environ | {'RAYON_NUM_THREADS': '1'})
        try:
            for index, (group, data, params) in enumerate(cases(cfg)):
                case = dict(baskets=data, params=asdict(params),
                            skip_comparators=not cfg.get('include_comparators', True))
                proc.stdin.write(json.dumps(case) + '\n')
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    raise RuntimeError('verification worker stopped; inspect worker.stderr')
                rust = json.loads(line)
                expected = reference(data, params)
                hashes = {}
                outputs = dict(rust['variants'])
                for variant in ('full', 'left-only', 'parent-only', 'no-interval', 'start-scan', 'no-interval-no-skip'):
                    outputs['python-' + variant] = proposed(data, params, variant=variant)
                for method in (('window-apriori', 'global-localize', 'fixed-tag') if cfg.get('include_comparators', True) else ()):
                    if method != 'fixed-tag' or params.min_lag == params.max_lag:
                        outputs['python-' + method] = comparator(data, params, method=method)
                for name, actual in outputs.items():
                    delta = difference(expected, actual)
                    mismatches.update(delta)
                    comparisons[name] += 1
                    hashes[name] = hashed(actual)
                    if actual != expected:
                        write_json(folder / 'failure.json', dict(case=case, method=name, expected=expected, actual=actual))
                        raise AssertionError(f'{group} case {index}, method {name}: {delta}')
                if params.max_lag == 0:
                    ordinary = reference(data, CooccurrenceParameters(params.window_span, params.threshold))
                    for name, actual in [('ordinary-rust', rust['ordinary'])] + [
                            ('collapsed-' + name, collapse(rows)) for name, rows in outputs.items()]:
                        delta = difference(ordinary, actual, itemsets=True)
                        mismatches.update(delta)
                        zero_comparisons += 1
                        if actual != ordinary:
                            write_json(folder / 'failure.json', dict(case=case, method=name, expected=ordinary, actual=actual))
                            raise AssertionError(f'lag zero case {index}, method {name}: {delta}')
                counts[group] += 1
                log.write(json.dumps(dict(index=index, group=group, **case, oracle=expected,
                    oracle_sha256=hashed(expected), output_sha256=hashes), separators=(',', ':')) + '\n')
                if (index + 1) % 2000 == 0:
                    print(f'EX-1 {index + 1} cases, {sum(comparisons.values())} pair comparisons, '
                          f'{time.monotonic() - started:.1f}s', flush=True)
            proc.stdin.close()
            if proc.wait(timeout=30):
                raise RuntimeError('worker returned a failure')
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
            proc.stdout.close()
    report = dict(run_id=run_id, status='passed', completed_at=datetime.now(timezone.utc).isoformat(),
        cases=sum(counts.values()), groups=dict(counts), comparisons=dict(comparisons),
        pair_comparisons=sum(comparisons.values()), lag_zero_comparisons=zero_comparisons,
        mismatches=dict(mismatches), wall_seconds=time.monotonic() - started,
        case_archive_sha256=digest(folder / 'cases.jsonl.gz'), binary_sha256=manifest['binary_sha256'],
        support_semantics=cfg.get('support_semantics', 'antecedent-window-v2'),
        exact_match_required=True, pattern_f1=1.0, dense_start_jaccard=1.0)
    write_json(folder / 'report.json', report)
    target = publish_metadata(folder, ['manifest.json', 'report.json'])
    (target / 'summary.md').write_text(f'# EX-1: {run_id}\n\n'
        f'{report["cases"]:,} cases; {report["pair_comparisons"]:,} exact pair comparisons; '
        f'{zero_comparisons:,} lag-zero comparisons. All mismatches: 0.\n\n'
        'The independent oracle enumerates original windows and end times. '
        'Complete case inputs, oracle outputs and comparison hashes are retained in the local run archive.\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'experiments/configs/iccde2027_ex1.json')
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    run(args.config.resolve(), args.run_id)
