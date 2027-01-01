#!/usr/bin/env python3
"""Run the frozen TAIMMA EX-3/4 specification; see --help and the report README."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.taimma.runner import run


def cancel_trial(signum, frame):
    """Terminate our isolated worker groups when the runner is interrupted."""
    del frame
    table = subprocess.check_output(['ps', '-axo', 'pid=,ppid=,pgid='], text=True)
    for line in table.splitlines():
        _, parent, group = map(int, line.split())
        if parent == os.getpid() and group != os.getpgrp():
            try:
                os.killpg(group, signal.SIGTERM)
            except ProcessLookupError:
                pass
    raise SystemExit(128 + signum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--config', type=Path, default=ROOT / 'experiments/configs/taimma2027.json')
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--report-only', action='store_true')
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id or not args.run_id.startswith('taimma-'):
        parser.error('run-id must be a single name beginning taimma-')
    (ROOT / 'runs').mkdir(exist_ok=True)
    with (ROOT / 'runs' / f'.{args.run_id}.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('this run already has an active runner')
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, cancel_trial)
        if not args.report_only:
            run(json.loads(args.config.read_text()), args.run_id, args.pilot, args.resume)
        from experiments.taimma.report import report
        report(ROOT / 'runs' / args.run_id)


if __name__ == '__main__':
    main()
