"""Independent interval/pair enumeration verifies our declared reconstructions.

This verifies code against the written interpretation, NOT fidelity to missing
author implementations or the unspecified TW-Apriori merge/count policies.
"""
from fractions import Fraction
from itertools import product

import numpy as np

from experiments.iccde.local_references import (
    glsp_counts, glsp_frontiers, itemsets, select, ssp_counts, ssp_frontiers,
)


def explicit(left, right, start, end, low=1, high=None, mode='head'):
    pairs = [(a,b) for a in range(start,end+1) if left[a]
             for b in range(start,end+1) if right[b] and b-a >= low
             and (high is None or b-a <= high)]
    if mode == 'head':
        return len({a for a,b in pairs})
    if mode == 'tail':
        return len({b for a,b in pairs})
    if mode == 'pairs':
        return len(pairs)
    # Exhaustively enumerate compatible, temporally non-overlapping episodes.
    def best(after):
        return max([0]+[1+best(b) for a,b in pairs if a > after])
    return best(start-1)


def test_interval_counts_match_independent_enumeration():
    rng=np.random.default_rng(387)
    for _ in range(24):
        left,right=rng.random((2,7)) < .4
        for mode in ('head','tail','nonoverlap'):
            got=ssp_counts(left,right,mode)
            for s in range(7):
                for e in range(s,7):
                    assert got[s,e]==explicit(left,right,s,e,mode=mode)
        for mode,low,count_mode in [('tail-inclusive',0,'tail'),('tail-strict',1,'tail'),('pairs-strict',1,'pairs')]:
            for lag in (0,1,3,9):
                got=glsp_counts(left,right,lag,mode)
                for s in range(7):
                    for e in range(s,7):
                        assert got[s,e]==explicit(left,right,s,e,low,lag,count_mode)


def brute_patterns(data, support, confidence, minwin=None, lag=2, mode='nonoverlap'):
    ssp=minwin is not None
    alphabet=itemsets(data) if ssp else sorted({tuple(b) for b in data if b})
    result=set()
    for x,y in product(alphabet,repeat=2):
        if ssp and set(x)&set(y):
            continue
        left=[set(x)<=set(b) if ssp else tuple(b)==x for b in data]
        right=[set(y)<=set(b) if ssp else tuple(b)==y for b in data]
        for s in range(len(data)):
            for e in range(s,len(data)):
                if ssp and (s%minwin or ((e+1)%minwin and e!=len(data)-1) or e-s+1<minwin):
                    continue
                a=sum(left[s:e+1]); b=sum(right[s:e+1])
                c=explicit(left,right,s,e,0 if mode=='tail-inclusive' else 1,
                           None if ssp else lag, mode if ssp else ('pairs' if mode=='pairs-strict' else 'tail'))
                if a and Fraction(c,e-s+1)>=support and Fraction(c,a)>=confidence:
                    if not ssp or (Fraction(a,e-s+1)>=support and Fraction(b,e-s+1)>=support):
                        result.add((x,y))
    return result


def test_frontier_selection_equals_independent_full_interval_queries():
    rng=np.random.default_rng(93)
    for _ in range(5):
        data=[(np.flatnonzero(rng.random(3)<.45)+1).tolist() for _ in range(7)]
        for mode in ('nonoverlap','head','tail'):
            for minimum in (1,2,4,8):
                rows=ssp_frontiers(data,minimum,mode)
                for support,confidence in product([Fraction(1,7),Fraction(1,3),Fraction(2,3)],[Fraction(1,3),Fraction(1)]):
                    assert select(rows,support,confidence)==brute_patterns(data,support,confidence,minimum,mode=mode)
        for mode in ('tail-inclusive','tail-strict','pairs-strict'):
            rows=glsp_frontiers(data,2,mode)
            for support,confidence in product([Fraction(1,7),Fraction(1,3),Fraction(2,3)],[Fraction(1,3),Fraction(1)]):
                assert select(rows,support,confidence)==brute_patterns(data,support,confidence,lag=2,mode=mode)


def test_published_ssp_table5_example_and_ambiguous_shared_matches():
    # Table 2, first five records: (i1,1) at 1,3,5; (i1,2) at 2,4.
    left=np.array([1,0,1,0,1],dtype=bool)
    right=~left
    assert ssp_counts(left,right,'nonoverlap')[0,4]==2
    assert Fraction(2,5)==Fraction('0.4')
    assert Fraction(2,3)>Fraction('0.66')  # Table 5 rounded confidence .67.
    left=np.array([1,1,0],dtype=bool); right=np.array([0,0,1],dtype=bool)
    assert [ssp_counts(left,right,m)[0,2] for m in ('nonoverlap','head','tail')]==[1,2,1]
    assert [glsp_counts(left,right,2,m)[0,2] for m in ('tail-inclusive','tail-strict','pairs-strict')]==[1,1,2]


def test_glsp_symbol_mapping_keeps_baskets_empty_times_and_same_start_issue():
    data=[[1,2],[],[3]]
    assert select(glsp_frontiers(data,1,'tail-strict'),'1/3','1/2')==set()
    assert select(glsp_frontiers(data,2,'tail-strict'),'1/3','1/2')=={((1,2),(3,))}
    # G-LSP's formal inclusive count can accept A->A at one timestamp.
    assert select(glsp_frontiers([[1]],1,'tail-inclusive'),'1','1')=={((1,),(1,))}
    assert select(glsp_frontiers([[1]],1,'tail-strict'),'1','1')==set()
