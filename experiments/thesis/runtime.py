"""Serial subprocess measurements, timeouts, memory limits and durable manifests."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone


def digest(path):
    sha = hashlib.sha256()
    with open(path, 'rb') as source:
        for chunk in iter(lambda: source.read(1 << 20), b''):
            sha.update(chunk)
    return sha.hexdigest()


def write_json(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))
    tmp.replace(path)


def process_tree_rss(pid):
    proc = subprocess.run(['ps', '-axo', 'pid=,ppid=,rss='], capture_output=True, text=True)
    if proc.returncode:
        return None
    rows = [tuple(map(int, line.split())) for line in proc.stdout.splitlines() if line.strip()]
    descendants = {pid}
    while True:
        children = {p for p, parent, _ in rows if parent in descendants}
        new = descendants | children
        if new == descendants:
            break
        descendants = new
    return sum(rss for p, _, rss in rows if p in descendants) * 1024


def execute(command, folder, timeout, memory_bytes, threads=1):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # time's kernel high-water mark supplements sampled process-tree memory.
    command = ['/usr/bin/time', '-l' if sys.platform == 'darwin' else '-v',
               '-o', str(folder / 'resource.txt'), *map(str, command)]
    env = os.environ | dict(RAYON_NUM_THREADS=str(threads), OMP_NUM_THREADS=str(threads),
                            OPENBLAS_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads),
                            PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', LC_ALL='C')
    # Check monitoring permission before creating a detached child process.
    if process_tree_rss(os.getpid()) is None:
        raise RuntimeError('process-tree RSS monitoring is unavailable')
    started_at = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    peak = 0
    status = None
    with open(folder / 'stdout.txt', 'w') as stdout, open(folder / 'stderr.txt', 'w') as stderr:
        proc = subprocess.Popen(command, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        while proc.poll() is None:
            usage = process_tree_rss(proc.pid)
            if usage is not None:
                peak = max(peak, usage)
            if time.monotonic() - start > timeout:
                status = 'timeout'
            elif usage is not None and usage > memory_bytes:
                status = 'memory_limit'
            if status:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                break
            time.sleep(.1)
    elapsed = time.monotonic() - start
    result = dict(status=status or ('ok' if proc.returncode == 0 else 'error'),
                  returncode=proc.returncode, wall_seconds=elapsed,
                  sampled_peak_tree_rss_bytes=peak or None, command=command,
                  started_at=started_at, timeout_seconds=timeout, memory_limit_bytes=memory_bytes)
    if (folder / 'resource.txt').exists():
        from experiments.run.thesis_ablation import peak_rss_bytes
        try:
            result['peak_rss_bytes'] = peak_rss_bytes((folder / 'resource.txt').read_text(), sys.platform)
        except (TypeError, IndexError, ValueError):
            result['peak_rss_bytes'] = None
    if result['status'] == 'ok':
        try:
            result.update(json.loads((folder / 'stdout.txt').read_text().splitlines()[-1]))
        except (ValueError, IndexError):
            result['status'] = 'invalid_output'
    else:
        result['error_tail'] = (folder / 'stderr.txt').read_text()[-3000:]
        if result['status'] == 'error' and 'BaselineUnavailable' in result['error_tail']:
            result['status'] = 'unavailable'
    write_json(folder / 'measurement.json', result)
    return result
