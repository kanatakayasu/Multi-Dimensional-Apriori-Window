"""Provenance shared by ICCDE EX-1 and EX-2, separate from archived EX-3/4."""
from datetime import datetime, timezone
import json
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil

from experiments.taimma.runner import ROOT, command, source_paths
from experiments.thesis.runtime import digest, write_json


def freeze(run_id, config, config_path):
    if Path(run_id).name != run_id or not run_id.startswith('iccde-'):
        raise ValueError('run-id must be a single name beginning iccde-')
    folder = ROOT / 'runs' / run_id
    folder.mkdir(parents=True, exist_ok=False)
    paths = source_paths() + [config_path]
    paths += [p for p in (ROOT / 'experiments/iccde').glob('*.py') if p.name != 'report.py']
    sources = {str(p.relative_to(ROOT)): digest(p) for p in paths}
    for rel in sources:
        target = folder / 'source' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)
    binary = ROOT / config.get('worker_binary', 'runs/iccde-build/timing/release/iccde_worker')
    shutil.copy2(binary, folder / 'worker')
    (folder / 'working-tree.patch').write_text(command(['git', 'diff', 'HEAD', '--binary']))
    manifest = dict(run_id=run_id, created_at=datetime.now(timezone.utc).isoformat(),
        config=config, config_path=str(config_path.relative_to(ROOT)), sources=sources,
        binary_sha256=digest(binary), git_head=command(['git', 'rev-parse', 'HEAD']),
        git_status=command(['git', 'status', '--short']),
        environment=dict(platform=platform.platform(), python=platform.python_version(),
            numpy=importlib.metadata.version('numpy'),
            rustc=command(['rustc', '-Vv']), cargo=command(['cargo', '-V']),
            cpu=command(['sysctl', '-n', 'machdep.cpu.brand_string']),
            memory=command(['sysctl', '-n', 'hw.memsize']), cpus=os.cpu_count(), threads=1,
            cache_policy='No cache flush or hidden warmup. Inputs generated before randomized serial trials.'))
    write_json(folder / 'manifest.json', manifest)
    return folder, manifest


def publish_metadata(folder, names):
    target = ROOT / 'experiments/reports' / folder.name
    target.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copy2(folder / name, target / name)
    return target
