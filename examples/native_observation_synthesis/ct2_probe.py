"""Exposed CT2 mechanism probe, not independent qualification.
Reuse native synthesis data, monomials, modular fitting and symbolic judge.
Learn a parity character from paired observations; verify that projecting
onto that character preserves every exact solution on the symmetric domain.
"""
import experiment as e
import itertools, json, time, hashlib, pathlib
import numpy as np
from fractions import Fraction
import sympy as sp

def character(rows, labels, flips):
    lookup=dict(zip(rows,labels))
    for cols in flips:
        pairs=[(y,lookup.get(tuple(-v if j in cols else v for j,v in enumerate(x)))) for x,y in lookup.items()]
        if all(b is not None and b==-a for a,b in pairs):
            return tuple(cols)
    return None

def fit(rows, labels, cols=None):
    original=e.terms
    counts=[]
    def terms(d):
        ts=original(d)
        if cols is not None:
            ts=[t for t in ts if sum(j in cols for j in t)%2]
        counts.append(len(ts))
        return ts
    e.terms=terms
    try:
        # Empty projected degree is handled by the original exact dual check.
        cap, attempts, elapsed=e.fit(rows,labels)
        assert e.prove(cap)
        return cap,counts,attempts
    finally:
        e.terms=original

def main():
    rows,labels=e.data()
    # The paired first-column reflection is an explicit domain symmetry.
    flips=[tuple(range(k,9,3)) for k in range(3)]
    t=time.perf_counter()
    seed,counts,_=fit(rows,labels)
    cols=character(rows,labels,flips)
    assert cols is not None
    # Verify projection algebraically on the acquired invariant, not merely samples.
    projected=dict(degree=seed['degree'],terms=[(a,b) for a,b in seed['terms'] if sum(j in cols for j in a)%2])
    assert e.prove(projected)
    policy=json.dumps({'odd_columns':cols,'scope':'paired first-column reflection'},sort_keys=True)
    acquisition_s=time.perf_counter()-t
    def arm(mode):
        start=time.perf_counter()
        selected=tuple(json.loads(policy)['odd_columns']) if mode in ('retained','restored') else character(rows,labels,flips) if mode in ('informed','withdrawn') else None
        cap,n,attempts=fit(rows,labels,selected)
        assert e.prove(cap)
        return dict(seconds=time.perf_counter()-start,columns=n,total_columns=sum(n),capability=cap,attempts=attempts)
    arms={m:arm(m) for m in ('fixed','retained','informed','withdrawn','restored')}
    assert arms['retained']['capability']==arms['restored']['capability']==arms['informed']['capability']==arms['withdrawn']['capability']
    receipt=dict(scope='exposed same-family policy projection probe; no CT2 promotion',source_sha256=e.digest(__file__),base_sha256=e.digest(e.__file__),policy=policy,policy_sha256=hashlib.sha256(policy.encode()).hexdigest(),policy_bytes=len(policy.encode()),seed_columns=counts,acquisition_seconds=acquisition_s,arms=arms,ct2='UNKNOWN',limitations=['same-family replay','informed comparator can reconstruct','no cross-family or full economic accounting','no independent qualification'])
    pathlib.Path('ct2_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    main()
