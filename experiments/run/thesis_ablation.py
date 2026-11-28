"""Isolated, uncapped experiment C measurements; no historical results are read.

Build ablation_worker twice: normal and --features window-metrics with separate
--target-dir. Supply those paths via --binary and --count-binary. Input is JSON
list of baskets (including empty baskets), or generate the experiment C series.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

VARIANTS = ('Naive', 'Stride-only', 'Pruning-only', 'Full')


def synthetic(length, items, seed):
    """Same LCG and overlapping epochs as the existing ablation.rs generator."""
    if length < 1 or items < 1:
        raise ValueError('length and items must be positive')
    epoch = length // items + 100
    step = max(1, epoch - 100)
    starts = [(i * step) % length for i in range(items)]
    state = seed
    result = []
    for t in range(length):
        basket = []
        for i, start in enumerate(starts):
            end = (start + epoch) % length
            inside = start <= t < end if start <= end else t >= start or t < end
            state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
            if (state >> 11) / (1 << 53) < (.8 if inside else .05):
                basket.append(i)
        result.append(basket)
    return result


def peak_rss_bytes(report, platform):
    if platform == 'darwin':
        return int(re.search(r'(\d+)\s+maximum resident set size', report)[1])
    if platform.startswith('linux'):
        return 1024 * int(re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)', report)[1])
    raise RuntimeError('peak RSS measurement requires macOS or Linux')


def worker(binary, variant, source, window, threshold, rss_path=None):
    command = [str(Path(binary).resolve()), variant, str(source), str(window), str(threshold)]
    if rss_path is not None:
        if sys.platform != 'darwin' and not sys.platform.startswith('linux'):
            raise RuntimeError('peak RSS measurement requires macOS or Linux')
        command = ['/usr/bin/time', '-l' if sys.platform == 'darwin' else '-v',
                   '-o', str(rss_path), *command]
    proc = subprocess.run(command, text=True, capture_output=True, check=False,
                          env=os.environ | {'LC_ALL': 'C'})
    if proc.returncode:
        raise RuntimeError(f'{variant}: worker/measurement failed ({proc.returncode}): {proc.stderr}')
    result = json.loads(proc.stdout)
    if rss_path is not None:
        result['peak_rss_bytes'] = peak_rss_bytes(rss_path.read_text(), sys.platform)
    return result


def measure(binary, count_binary, source, window, threshold):
    rows = []
    expected = None
    with tempfile.TemporaryDirectory(prefix='thesis-ablation-') as tmp:
        for variant in VARIANTS:
            timed = worker(binary, variant, source, window, threshold, Path(tmp) / 'rss.txt')
            counted = worker(count_binary, variant, source, window, threshold)
            if timed['window_evaluations'] is not None or counted['window_evaluations'] is None:
                raise ValueError('supply an uninstrumented binary and a window-metrics binary')
            if timed['result'] != counted['result']:
                raise ValueError(f'{variant}: timed/counting output mismatch')
            if expected is None:
                expected = timed['result']
            if timed['result'] != expected:
                raise ValueError(f'{variant}: output differs from Naive')
            # Lists preserve duplicates and separate components; never compare only counts/unions.
            timed.pop('result')
            timed['window_evaluations'] = counted['window_evaluations']
            timed['exact_match'] = True
            rows.append(timed)
    for row in rows:
        row['speedup'] = rows[0]['elapsed_ms'] / row['elapsed_ms'] if row['elapsed_ms'] else None
        count = rows[0]['window_evaluations']
        row['evaluation_reduction'] = 1 - row['window_evaluations'] / count if count else None
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--count-binary', required=True)
    parser.add_argument('--input', type=Path, help='JSON baskets; omitted: generate synthetic input')
    parser.add_argument('--length', type=int, default=100000)
    parser.add_argument('--items', type=int, default=48)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--window-span', type=int, default=120)
    parser.add_argument('--threshold', type=int, default=50)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='thesis-input-') as tmp:
        source = args.input
        if source is None:
            source = Path(tmp) / 'input.json'
            source.write_text(json.dumps(synthetic(args.length, args.items, args.seed)))
        rows = measure(args.binary, args.count_binary, source, args.window_span, args.threshold)
    print(json.dumps({'window_span': args.window_span, 'threshold': args.threshold,
                      'max_length': None, 'rows': rows}, indent=2))


if __name__ == '__main__':
    main()
