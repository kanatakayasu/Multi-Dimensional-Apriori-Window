import os
from pathlib import Path
import random

import pytest

from apriori_window.python.lagged.common import RangeParameters
from dataclasses import asdict
from experiments.iccde.glsp_common_f1 import direct_atomic_ground_truth
from experiments.iccde.local_interval_run import Worker, assert_native, native_query
from experiments.iccde.local_interval_eval import ssp_atomic_evidence, select_periods
from experiments.iccde.local_paper_methods import glsp_procedure_evidence


@pytest.fixture
def worker(tmp_path):
    binary=Path(os.environ.get('ICCDE_LOCAL_WORKER','runs/iccde-ex1-local-build/timing/release/iccde_local_worker')).resolve()
    if not binary.exists():
        pytest.skip('Build the EX-1 Rust release worker to run native integration tests')
    w=Worker(binary,tmp_path/'stderr')
    yield w
    w.close()


def test_native_common_worker_matches_independent_python_periods_and_counts(worker):
    rng=random.Random(120403)
    for _ in range(15):
        data=dict(baskets=[[] if (x:=rng.randrange(4))==0 else [x] for _ in range(rng.randrange(2,16))],
                  params=asdict(RangeParameters(window_span=3,threshold=2,min_lag=1,max_lag=3)))
        expected=direct_atomic_ground_truth(data['baskets'],RangeParameters(**data['params']))
        assert_native(worker,native_query(data,'full'),expected)
        for mode in ['pairs-strict','tail-strict']:
            raw=glsp_procedure_evidence(data['baskets'],3,count_mode=mode)
            assert_native(worker,native_query(data,'glsp',mode),raw)
            for sup,conf in [('1/8','1/3'),('1/2','1')]:
                assert_native(worker,native_query(data,'glsp',mode,sup,conf),select_periods(raw,sup,conf))
        for mode in ['nonoverlap','head','tail']:
            for mw in [1,3,20]:
                raw=ssp_atomic_evidence(data['baskets'],mw,'1/8',mode)
                assert_native(worker,native_query(data,'sspm',mode,'1/8',minwin=mw),raw)
                assert_native(worker,native_query(data,'sspm',mode,'1/8','2/3',mw),select_periods(raw,'1/8','2/3'))


def test_batch_rebuilds_and_returns_same_full_output(worker):
    data=dict(baskets=[[1],[1],[2],[],[1],[2]],
              params=asdict(RangeParameters(window_span=3,threshold=2,min_lag=1,max_lag=2)))
    q=native_query(data,'full'); q['repetitions']=3
    out=assert_native(worker,q,direct_atomic_ground_truth(data['baskets'],RangeParameters(**data['params'])))
    assert out['measurement']['batch_repetitions']==3
    assert out['measurement']['mining_seconds']>0
