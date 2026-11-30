"""Unmodified SPMF POERMH adapter: build provenance and candidate completeness."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile

from apriori_window_pair.python.common import RangeParameters
from apriori_window_pair.python.comparators import localize_candidates
from experiments.iccde.common import ROOT, publish_metadata
from experiments.iccde.correctness import hashed
from experiments.thesis.runtime import digest, write_json

BUILD = ROOT / 'runs/iccde-poermh-build'
SOURCE = ROOT / 'runs/iccde-poermh-source-20261130'
JAVA = Path(os.environ.get('ICCDE_JAVA_HOME', '/opt/homebrew/opt/openjdk')) / 'bin/java'
JAVA_OPTIONS = ['-Xms32m', '-Xmx7g', '-XX:+UseSerialGC', '-XX:ActiveProcessorCount=1']


def build_java():
    expected = json.loads((ROOT / 'paper/ICCDE2027/research/poermh_source.json').read_text())
    assert digest(SOURCE / 'spmf.zip') == expected['archive_sha256']
    with zipfile.ZipFile(SOURCE / 'spmf.zip') as archive:
        for name in archive.namelist():
            if name.startswith('ca/pfv/spmf/') and name.endswith('.java'):
                target = SOURCE / 'source' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                data = archive.read(name)
                if target.exists():
                    assert target.read_bytes() == data, f'native source was modified: {name}'
                else:
                    target.write_bytes(data)
    classes = BUILD / 'classes'
    classes.mkdir(parents=True, exist_ok=True)
    wrapper = ROOT / 'experiments/iccde/java/PoermhBridge.java'
    subprocess.run([JAVA.with_name('javac'), '-d', classes, '-sourcepath', SOURCE / 'source', wrapper], check=True)
    sources = {}
    for cls in classes.rglob('*.class'):
        rel = cls.relative_to(classes)
        native = SOURCE / 'source' / rel.parent / (rel.stem.split('$')[0] + '.java')
        if native.exists():
            sources[str(native.relative_to(ROOT))] = digest(native)
    manifest = dict(native_archive_sha256=expected['archive_sha256'], native_sources=sources,
        adapter_sha256=digest(wrapper), java=str(JAVA.resolve()), java_binary_sha256=digest(JAVA),
        java_version=subprocess.run([JAVA, '-version'], capture_output=True, text=True, check=True).stderr,
        java_options=JAVA_OPTIONS, classes={str(p.relative_to(classes)):digest(p) for p in classes.rglob('*.class')},
        native_changes='None. The adapter suppresses native debug stdout, transforms input, and exports candidates.')
    write_json(BUILD / 'java_manifest.json', manifest)
    print(json.dumps(manifest, indent=2))


def check(run_id):
    folder = ROOT / 'runs' / run_id
    folder.mkdir(parents=True, exist_ok=False)
    original = ROOT / 'runs/iccde-20261130-ex1-v1'
    previous = json.loads((original / 'report.json').read_text())
    archive = original / 'cases.jsonl.gz'
    assert digest(archive) == previous['case_archive_sha256']
    shutil.copytree(BUILD / 'classes', folder / 'classes')
    worker = BUILD / 'rust/release/poermh_worker'
    shutil.copy2(worker, folder / 'worker')
    manifest = dict(run_id=run_id, created_at=datetime.now(timezone.utc).isoformat(),
        java=json.loads((BUILD / 'java_manifest.json').read_text()), worker_sha256=digest(worker),
        original_cases=str(archive.relative_to(ROOT)), original_cases_sha256=digest(archive),
        checker_sha256=digest(Path(__file__)))
    write_json(folder / 'manifest.json', manifest)
    counts, native_calls, cache_hits, tagged_cases = Counter(), 0, 0, 0
    candidates_total, missing, checks = 0, 0, 0
    started = time.monotonic()
    stderr = (folder / 'stderr.txt').open('w')
    java = subprocess.Popen([JAVA, *JAVA_OPTIONS, '-cp', folder / 'classes', 'PoermhBridge', '--server'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, text=True, bufsize=1)
    rust = subprocess.Popen([folder / 'worker', '--check'], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=stderr, text=True, bufsize=1)
    sequence, cache = None, {}
    try:
        with gzip.open(archive, 'rt') as source, gzip.open(folder / 'checks.jsonl.gz', 'wt') as log:
            for line in source:
                original_case = json.loads(line)
                data, p, expected = original_case['baskets'], RangeParameters(**original_case['params']), original_case['oracle']
                assert hashed(expected) == original_case['oracle_sha256']
                normalized = [sorted(set(b)) for b in data]
                if normalized != sequence:
                    sequence, cache = normalized, {}
                    (folder / 'input.txt').write_text(''.join(' '.join(map(str,b)) + '\n' for b in normalized))
                effective = min(p.max_lag, p.window_span)
                cache_key = (p.threshold, effective, p.min_lag == 0)
                if cache_key not in cache:
                    args = [folder / 'input.txt', p.threshold, effective, str(p.min_lag == 0).lower(), folder / 'candidates.jsonl']
                    java.stdin.write('\t'.join(map(str,args)) + '\n'); java.stdin.flush()
                    response = java.stdout.readline()
                    if not response: raise RuntimeError('Java stopped; inspect stderr')
                    stats = json.loads(response)
                    candidates = [json.loads(x) for x in (folder / 'candidates.jsonl').read_text().splitlines()]
                    assert len(candidates) == stats['candidates']
                    cache[cache_key] = candidates
                    native_calls += 1
                else:
                    candidates = cache[cache_key]; cache_hits += 1
                keys = {(tuple(r['left']), tuple(r['right'])) for r in candidates}
                expected_keys = {(tuple(r['left']), tuple(r['right'])) for r in expected}
                absent = expected_keys - keys
                missing += len(absent)
                case = dict(baskets=data, params=asdict(p), candidates=candidates)
                rust.stdin.write(json.dumps(case) + '\n'); rust.stdin.flush()
                response = rust.stdout.readline()
                if not response: raise RuntimeError('Rust stopped; inspect stderr')
                outputs = [json.loads(response), localize_candidates(data, p, keys)]
                if absent or any(v != expected for v in outputs):
                    write_json(folder / 'failure.json', dict(case=case, oracle=expected, actual=outputs))
                    raise AssertionError(f'case {original_case["index"]}: missing candidates or output difference')
                checks += 1; tagged_cases += int(p.min_lag == 0); counts[original_case['group']] += 1
                candidates_total += len(keys)
                log.write(json.dumps(dict(index=original_case['index'], candidates=len(keys),
                    candidate_sha256=hashed(sorted(keys)), oracle_sha256=hashed(expected), output_sha256=hashed(outputs[0]))) + '\n')
                if checks % 2000 == 0: print(checks, 'cases', round(time.monotonic()-started,1), 's', flush=True)
        for proc in [java,rust]:
            proc.stdin.close()
            if proc.wait(timeout=30): raise RuntimeError('verification child failed')
    finally:
        for proc in [java,rust]:
            if proc.poll() is None: proc.terminate(); proc.wait(timeout=10)
        stderr.close()
    assert not (folder / 'stderr.txt').read_text().strip()
    result = dict(run_id=run_id, status='passed', cases=checks, groups=dict(counts),
        native_calls=native_calls, cached_candidate_reuses=cache_hits, tagged_cases=tagged_cases,
        candidate_pair_checks=candidates_total, missing_candidates=missing, complete_output_mismatches=0,
        localization_comparisons=2*checks, wall_seconds=time.monotonic()-started,
        checks_sha256=digest(folder / 'checks.jsonl.gz'))
    write_json(folder / 'report.json', result)
    publish_metadata(folder, ['manifest.json','report.json'])
    print(json.dumps(result,indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build','check'])
    parser.add_argument('--run-id', default='iccde-20261130-poermh-check-v1')
    args = parser.parse_args()
    if args.action == 'build': build_java()
    else: check(args.run_id)
