"""Fresh, resumable thesis A–E runs. Each trial has its own immutable job and logs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import pickle
import platform
import subprocess
import sys
import time
import importlib.metadata
from datetime import datetime, timezone

from experiments.thesis.config import CONFIG
from experiments.thesis import generate
from experiments.common import digest, write_json
from experiments.thesis.runtime import execute

ROOT = Path(__file__).resolve().parents[2]
MD = ROOT / 'apriori_window_md/target/release/thesis_worker'
ABLATION = ROOT / 'apriori_window_1d/target/release/ablation_worker'
COUNTER = ROOT / 'apriori_window_1d/target/metrics/release/ablation_worker'


def canonical_output(path):
    rows = []
    with open(path) as source:
        for line in source:
            r = json.loads(line)
            rows.append((tuple(r['pattern']), tuple(r['spatial_start']), r['start'], r['end']))
    return sorted(rows)


def wait_for_run(directory, output):
    """Queue a serial rerun behind a recorded run, preserving its measurements."""
    directory, output = Path(directory).resolve(), Path(output).resolve()
    if directory == output:
        raise ValueError('cannot wait for the output run itself')
    state_path = directory / 'stages.json'
    if not state_path.exists():
        raise ValueError(f'no stage state for preceding run: {directory}')
    output.mkdir(parents=True, exist_ok=True)
    queue = dict(after_run_dir=str(directory), status='waiting',
                 queued_at=datetime.now(timezone.utc).isoformat())
    write_json(output / 'queue.json', queue)
    print(f'WAIT for {directory}', flush=True)
    try:
        while True:
            state = json.loads(state_path.read_text())
            statuses = {stage.get('status') for stage in state.values()}
            if not statuses or statuses - {'running', 'finished'}:
                raise ValueError('preceding run is interrupted or has invalid stage state')
            if statuses == {'finished'}:
                break
            time.sleep(10)
    except BaseException:
        queue['status'] = 'interrupted'
        write_json(output / 'queue.json', queue)
        raise
    queue.update(status='released', released_at=datetime.now(timezone.utc).isoformat())
    write_json(output / 'queue.json', queue)


class Runner:
    def __init__(self, directory, config):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.config = config
        path = self.directory / 'config.json'
        if path.exists() and json.loads(path.read_text()) != config:
            raise ValueError('resuming requires identical config')
        write_json(path, config)
        records = self.directory / 'records.json'
        self.records = json.loads(records.read_text()) if records.exists() else []

    def record(self, row):
        self.records = [r for r in self.records if r['key'] != row['key']]
        self.records.append(row)
        write_json(self.directory / 'records.json', self.records)

    def trial(self, key, job, binary=None):
        folder = self.directory / 'trials' / key
        folder.mkdir(parents=True, exist_ok=True)
        job = dict(job)
        job['output'] = str(folder / ('output.jsonl' if binary == MD else 'output.pkl'))
        job_path = folder / 'job.json'
        measurement = folder / 'measurement.json'
        if job_path.exists() and json.loads(job_path.read_text()) != job:
            raise ValueError(f'job changed: {key}')
        write_json(job_path, job)
        if measurement.exists():
            result = json.loads(measurement.read_text())
        else:
            command = [binary, job_path] if binary else [sys.executable, '-m', 'experiments.thesis.trial_worker', str(job_path)]
            print(f'RUN {key}', flush=True)
            timeout = self.config['timeout_seconds']
            memory_limit = self.config['memory_limit_bytes']
            if key.startswith('E_'):
                timeout = self.config.get('real_timeout_seconds', timeout)
                memory_limit = self.config.get('real_memory_limit_bytes', memory_limit)
            if job.get('kind') == 'reference':
                timeout = self.config['reference_timeout_seconds']
            result = execute(command, folder,
                             timeout,
                             memory_limit, self.config['threads'])
            print(f"DONE {key}: {result['status']} ({result['wall_seconds']:.2f}s)", flush=True)
        record = dict(key=key, job=job, **result)
        self.record(record)
        return record

    def data(self, key, generator, *args, **kwargs):
        folder = self.directory / 'inputs'
        folder.mkdir(exist_ok=True)
        path = folder / f'{key}.tsv'
        trial_folder = self.directory / 'trials' / key / 'generation'
        trial_folder.mkdir(parents=True, exist_ok=True)
        job = dict(generator=generator.__name__, args=list(args), kwargs=kwargs, path=str(path))
        job_path = trial_folder / 'job.json'
        if job_path.exists() and json.loads(job_path.read_text()) != job:
            raise ValueError(f'generation job changed: {key}')
        write_json(job_path, job)
        measurement = trial_folder / 'measurement.json'
        if measurement.exists():
            result = json.loads(measurement.read_text())
        else:
            print(f'GENERATE {key}', flush=True)
            result = execute([sys.executable, '-m', 'experiments.thesis.generate_worker', job_path],
                             trial_folder, self.config['generation_timeout_seconds'],
                             self.config['memory_limit_bytes'], self.config['threads'])
        self.record(dict(key=f'{key}/generation', job=job, **result))
        if result['status'] != 'ok':
            return None
        if digest(path) != result['sha256']:
            raise ValueError(f'input changed: {key}')
        return path

    def proposed(self, key, path, spans, threshold, mode='batch', delta=None, repeats=None):
        records = []
        input_sha256 = digest(path)
        total = self.config['warmups'] + (self.config['repeats'] if repeats is None else repeats)
        for repeat in range(total):
            label = 'warmup' if repeat < self.config['warmups'] else f'repeat{repeat-self.config["warmups"]}'
            record = self.trial(f'{key}/{label}', dict(input=str(path), spans=spans, threshold=threshold,
                                                     mode=mode, delta=delta, input_sha256=input_sha256), MD)
            if label != 'warmup' or record['status'] != 'ok':
                records.append(record)
            # Repeat a resource failure is not a new successful measurement.
            if record['status'] != 'ok':
                break
        return records

    def accuracy(self):
        cases = []
        for seed in self.config['seeds']:
            cases.append((f'A1_seed{seed}', self.data(f'A1_seed{seed}', generate.accuracy_1d, seed), [24], 10))
            for shape in ['rectangle','moving','intermittent','expanding']:
                key = f'A2_{shape}_seed{seed}'
                cases.append((key, self.data(key, generate.accuracy_2d, seed, shape), [20,5], 30))
        for key, path, spans, threshold in cases:
            if path is None:
                continue
            reference = self.trial(f'{key}/reference', dict(kind='reference', input=str(path), spans=spans, threshold=threshold))
            if reference['status'] != 'ok':
                continue
            truth_path = reference['job']['output']
            truth = pickle.loads(Path(truth_path).read_bytes())
            expected = sorted((p, o, a, b + spans[0]) for (p,o), blocks in truth['blocks'].items() for a,b in blocks)
            proposed = self.proposed(key + '/proposed', path, spans, threshold)
            for row in proposed:
                if row['status'] == 'ok':
                    row['exact_match'] = canonical_output(row['job']['output']) == expected
                    if not row['exact_match']:
                        raise AssertionError(f'{key}: proposed output != independent GT')
            methods = self.config['grids_1d'] if len(spans) == 1 else self.config['grids_md']
            best = {}
            for method, parameters in methods.items():
                trials = []
                for index, params in enumerate(parameters):
                    params = params | ({'_compact_output': True} if method in ['Colocation','MZoom','D-Cube','CatchCore'] else {})
                    row = self.trial(f'{key}/{method}/grid{index:03}',
                                     dict(kind='baseline', method=method, input=str(path), truth=truth_path,
                                          spans=spans, threshold=threshold, params=params))
                    trials.append(row)
                    # An unavailable implementation/dependency is independent of parameter values.
                    if row['status'] == 'unavailable':
                        for remaining in range(index + 1, len(parameters)):
                            self.record(dict(key=f'{key}/{method}/grid{remaining:03}', status='unavailable',
                                             reason='same unavailable implementation',
                                             job=dict(method=method, params=parameters[remaining])))
                        break
                successful = [r for r in trials if r['status'] == 'ok']
                method_best = dict(completed=len(successful), declared=len(parameters), attempted=len(trials),
                                   statuses=dict(Counter(r['status'] for r in trials)))
                for task, metric in [('pattern','f1'), ('region','mean_jaccard')]:
                    eligible = [r for r in successful if r.get(task,{}).get(metric) is not None]
                    if eligible:
                        winner = max(eligible, key=lambda r:r[task][metric])
                        method_best[task] = dict(key=winner['key'], params=winner['job']['params'], **winner[task])
                best[method] = method_best
            write_json(self.directory / f'{key}_best.json', best)
            write_json(self.directory / 'records.json', self.records)

    def performance(self):
        cases = []
        for dims in [[100000],[1000,100],[100,100,10]]:
            cases.append((f'B_dimension{len(dims)}', dims, 20))
        cases += [(f'B_time{n}', [n,100],20) for n in [100,1000,10000,100000]]
        cases += [(f'B_space{n}', [1000,n],20) for n in [10,100,1000,10000]]
        cases += [(f'B_items{n}', [1000,100],n) for n in [20,40,60,80]]
        for key,dims,items in cases:
            path = self.data(key, generate.scalability, dims, items)
            if path is not None:
                self.proposed(key, path, [24] + [4]*(len(dims)-1), 15)

    def streaming(self):
        for d,dims in [(1,[100000]),(2,[1000,100]),(3,[100,100,10])]:
            if d == 1:
                path = self.data('D_1d',generate.ablation)
                spans,threshold = [120],50
            else:
                path = self.data(f'D_{d}d',generate.scalability,dims,20)
                spans,threshold = [24]+[4]*(d-1),15
            if path is None:
                continue
            batch = self.proposed(f'D_d{d}/batch',path,spans,threshold)
            expected = canonical_output(batch[0]['job']['output']) if batch and batch[0]['status']=='ok' else None
            for delta in sorted({v for v in [1,10,100,1000,dims[0]] if v<=dims[0]}):
                results = self.proposed(f'D_d{d}/delta{delta}',path,spans,threshold,'stream',delta)
                for row in results:
                    if row['status']!='ok': continue
                    row['exact_match'] = canonical_output(row['job']['output']) == expected if expected is not None else None
                    if row['exact_match'] is False: raise AssertionError('stream != batch')
                    outputs = [json.loads(line) for line in Path(row['job']['output']).read_text().splitlines()]
                    normal = [r for r in outputs if not r['end_of_stream']]
                    extra = [r['emitted_at']-r['end']-1 for r in normal]
                    if any(wait < 0 or wait >= delta for wait in extra):
                        raise AssertionError('stream emission outside the declared delay bound')
                    row['delay'] = dict(normal_intervals=len(normal), eof_intervals=len(outputs)-len(normal),
                                        mean_from_end=(sum(extra)/len(extra)+1) if extra else None,
                                        mean_extra=sum(extra)/len(extra) if extra else None,
                                        max_extra=max(extra) if extra else None,
                                        eof_fraction=(len(outputs)-len(normal))/len(outputs) if outputs else None)
                write_json(self.directory / 'records.json',self.records)

    def ablation(self):
        from experiments.run.thesis_ablation import synthetic
        source = self.directory / 'inputs/C_baskets.json'
        source.parent.mkdir(exist_ok=True)
        if not source.exists(): source.write_text(json.dumps(synthetic(100000,48,42)))
        manifest = dict(path=str(source), sha256=digest(source), generator='thesis_ablation.synthetic',
                        length=100000, items=48, seed=42, spans=[120], threshold=50)
        manifest_path = source.with_suffix('.manifest.json')
        if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
            raise ValueError('ablation input changed')
        write_json(manifest_path, manifest)
        expected = None
        for variant in ['Naive','Stride-only','Pruning-only','Full']:
            for repeat in range(self.config['warmups']+self.config['repeats']):
                label = 'warmup' if repeat==0 else f'repeat{repeat-1}'
                folder = self.directory / 'trials/C' / variant / label
                measurement = folder / 'measurement.json'
                result = json.loads(measurement.read_text()) if measurement.exists() else execute(
                    [ABLATION,variant,source,'120','50'],folder,self.config['timeout_seconds'],self.config['memory_limit_bytes'])
                if result['status']=='ok':
                    intervals = result.pop('result')
                    if expected is None: expected=intervals
                    result['exact_match'] = intervals==expected
                    if not result['exact_match']: raise AssertionError('ablation mismatch')
                self.record(dict(key=f'C/{variant}/{label}', **result))
                if result['status']!='ok': break
            folder=self.directory/'trials/C'/variant/'counter'
            measurement=folder/'measurement.json'
            counted=json.loads(measurement.read_text()) if measurement.exists() else execute(
                [COUNTER,variant,source,'120','50'],folder,self.config['timeout_seconds'],self.config['memory_limit_bytes'])
            if counted['status']=='ok':
                counted['exact_match']=counted.pop('result')==expected
                if not counted['exact_match']: raise AssertionError('counter mismatch')
            self.record(dict(key=f'C/{variant}/counter', **counted))

    def real(self):
        metadata=json.loads((ROOT/'experiments/reports/thesis_metadata.json').read_text())
        settings={'chicago':([4,3,3],3),'nypd':([4,3,3],5),'nyc311':([4,3,3],35),'nyc_311':([4,3,3],35),'usgs':([13,2,2,2],2)}
        for dataset in metadata['datasets']:
            if digest(ROOT/dataset['path']) != dataset['sha256']:
                raise ValueError(f'real input changed: {dataset["id"]}')
            spans,threshold=settings[dataset['id']]
            self.proposed('E_'+dataset['id'],ROOT/dataset['path'],spans,threshold)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--stages',default='ABCDE',type=lambda v: v.upper())
    parser.add_argument('--after-run-dir', type=Path,
                        help='Wait for this preceding run to finish before measuring; avoid concurrent trials.')
    parser.add_argument('--real-timeout-seconds', type=int,
                        help='Override the per-trial time limit for experiment E only; saved in the run config.')
    parser.add_argument('--real-memory-gib', type=int,
                        help='Override the process-tree memory limit for experiment E only, in GiB.')
    args=parser.parse_args()
    if not args.stages or set(args.stages) - set('ABCDE'):
        parser.error('--stages must contain only A, B, C, D, E')
    if args.real_timeout_seconds is not None and args.real_timeout_seconds <= 0:
        parser.error('--real-timeout-seconds must be positive')
    if args.real_memory_gib is not None and args.real_memory_gib <= 0:
        parser.error('--real-memory-gib must be positive')
    config = dict(CONFIG)
    if args.real_timeout_seconds is not None:
        config['real_timeout_seconds'] = args.real_timeout_seconds
    if args.real_memory_gib is not None:
        config['real_memory_limit_bytes'] = args.real_memory_gib * 1024**3
    if args.after_run_dir is not None:
        wait_for_run(args.after_run_dir, args.out)
    runner=Runner(args.out,config)
    snapshot=runner.directory/'source'
    snapshot.mkdir(exist_ok=True)
    paths=subprocess.check_output(['rg','--files','experiments/common.py','experiments/thesis','experiments/run', 'experiments/third_party', 'apriori_window_1d','apriori_window_md'],text=True).splitlines()
    sources={p:digest(ROOT/p) for p in paths if Path(p).suffix in ['.py','.rs','.toml','.lock','.jar','.java']
             and '/tests/' not in p and '/target/' not in p and not p.endswith(('report.py','metadata.py'))}
    environment=dict(platform=platform.platform(),python=sys.version,
               hardware=(subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string','hw.memsize','hw.logicalcpu'],text=True).splitlines()
                         if sys.platform=='darwin' else platform.processor()),
               logical_cpus=__import__('os').cpu_count(),git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
               packages={name:importlib.metadata.version(name) for name in ['numpy','scipy','pandas','esda','libpysal','matplotlib']},
               rust=subprocess.check_output(['rustc','--version'],text=True).strip(),
               source_sha256=sources,binary_sha256={str(p.relative_to(ROOT)):digest(p) for p in [MD,ABLATION,COUNTER]})
    env_path = runner.directory/'environment.json'
    if env_path.exists() and json.loads(env_path.read_text()) != environment:
        raise ValueError('source, binaries or environment changed; use a new run directory')
    write_json(env_path, environment)
    metadata_path = ROOT/'experiments/reports/thesis_metadata.json'
    saved_metadata = runner.directory/'metadata.json'
    if saved_metadata.exists() and saved_metadata.read_bytes()!=metadata_path.read_bytes():
        raise ValueError('real-data metadata changed; use a new run directory')
    saved_metadata.write_bytes(metadata_path.read_bytes())
    for name in paths:
        if name in sources:
            target=snapshot/name
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                target.write_bytes((ROOT/name).read_bytes())
    state_path = runner.directory/'stages.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    for stage in args.stages:
        state[stage] = dict(status='running', started_at=datetime.now(timezone.utc).isoformat())
        write_json(state_path, state)
        try:
            getattr(runner,dict(A='accuracy',B='performance',C='ablation',D='streaming',E='real')[stage])()
        except BaseException as error:
            state[stage].update(status='interrupted', error=str(error))
            write_json(state_path, state)
            raise
        state[stage].update(status='finished', finished_at=datetime.now(timezone.utc).isoformat())
        write_json(state_path, state)


if __name__=='__main__': main()
