"""One independent GT/baseline trial. Errors propagate to the parent manifest."""
import json
import pickle
import sys
import time
from pathlib import Path

from apriori_window.python.multidim.exact_reference import read_tsv_events
from experiments.thesis.scoring import score_output


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    events = read_tsv_events(job['input'], len(job['spans']))
    if job['kind'] == 'reference':
        from experiments.thesis.reference import exact_truth
        start = time.perf_counter()
        blocks, regions = exact_truth(events, job['spans'], job['threshold'])
        elapsed = time.perf_counter() - start
        Path(job['output']).write_bytes(pickle.dumps(dict(blocks=blocks, regions=regions)))
        result = dict(algorithm_seconds=elapsed, patterns=len(regions),
                      intervals=sum(len(v) for v in blocks.values()))
    else:
        truth = pickle.loads(Path(job['truth']).read_bytes())['regions']
        if len(job['spans']) == 1:
            from experiments.thesis.baselines_1d import run
            start = time.perf_counter()
            output = run(job['method'], events, job['params'])
        else:
            from experiments.thesis.baselines_md import run
            start = time.perf_counter()
            output = run(job['method'], events, job['params'],
                         known_patterns=list(truth) if job['method'] in ['LISA', 'ST-DBSCAN'] else None)
        elapsed = time.perf_counter() - start
        score_start = time.perf_counter()
        result = dict(algorithm_seconds=elapsed, **score_output(output, truth),
                      scoring_seconds=time.perf_counter() - score_start)
        # Native output is retained for review, then can be compressed/archived;
        # no full power-set expansion is required for tensor blocks.
        Path(job['output']).write_bytes(pickle.dumps(output))
    print(json.dumps(result, allow_nan=False))


if __name__ == '__main__':
    main()
