"""Small end-to-end verification only; outputs are not thesis research results."""
import argparse
import json
import pickle
from pathlib import Path
from experiments.thesis.config import CONFIG
from experiments.thesis.run import Runner, MD, canonical_output
from experiments.thesis.generate import write_events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    runner = Runner(args.out, CONFIG | dict(warmups=0, repeats=1))
    for d in [1,2,3,4]:
        source = runner.directory / f'{d}d.tsv'
        events = [((t,) + (0,) * (d-1), [1,2] if t in [0,1,4,5] else []) for t in range(8)]
        write_events(source, events)
        spans = [1] * d
        truth = runner.trial(f'{d}d/reference', dict(kind='reference', input=str(source), spans=spans, threshold=2))
        assert truth['status'] == 'ok', truth
        blocks = pickle.loads(Path(truth['job']['output']).read_bytes())['blocks']
        expected = sorted((p,o,a,b+spans[0]) for (p,o), ints in blocks.items() for a,b in ints)
        for mode, delta in [('batch',None), ('stream',1), ('stream',3), ('stream',8)]:
            record = runner.proposed(f'{d}d/{mode}{delta}', source, spans, 2, mode, delta)[0]
            assert record['status'] == 'ok', record
            assert canonical_output(record['job']['output']) == expected
    # Exercise scoring and subprocess source imports using each independent 1D adapter.
    for method in CONFIG['grids_1d']:
        record = runner.trial(f'1d/{method}', dict(kind='baseline', method=method,
            input=str(runner.directory/'1d.tsv'), truth=str(runner.directory/'trials/1d/reference/output.pkl'),
            spans=[1], threshold=2, params=CONFIG['grids_1d'][method][0]))
        assert record['status'] == 'ok', record
    resumed = Runner(args.out, runner.config)
    assert len(resumed.records) == len(runner.records)
    print(json.dumps(dict(status='ok', checks=len(runner.records), research_results=False)))


if __name__ == '__main__':
    main()
