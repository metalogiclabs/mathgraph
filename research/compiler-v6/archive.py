"""Reduce eight immutable V5 receipts to per-context integer costs.
Units are 1/32768 nanosecond so both holdout medians sum exactly."""
from pathlib import Path
import json,statistics,itertools,hashlib
costs=[[0,0] for _ in range(32)]
runs=sorted(Path('receipts').glob('v5-*'))
assert len(runs)==8
for r in runs:
    x=json.loads((r/'timings.json').read_text())
    plans=json.loads((r/'plans.json').read_text())
    assert len(plans)==100
    for i,p in enumerate(plans):
        for h,R in enumerate([10**6,10**8,10**9,10**10]):
            k=16*(h//2)+8*x['arm']+4*(x['cc']=='clang++')+2*(p['model']!='av1')+h%2
            for a in (0,1):
                j=p['winner'] if a else 0
                costs[k][a]+=R*sum(statistics.median(t[i][j]) for t in x['test'])+32768*a*sum(p['fees'])
assert all(d and f and d!=f for d,f in costs)
print('archive',json.dumps(costs,separators=(',',':')))
