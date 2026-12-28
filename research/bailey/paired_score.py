"""Paired checks on the same controls, sensor values and initial states."""
from math import sqrt
import sys

pairs={}
conflicts={}
for line in sys.stdin:
    if line.startswith("CONFLICT "):
        _,s,*values=line.split()
        conflicts[int(s)]=list(map(int,values))
    if line.startswith("PAIR "):
        _,seed,arm,*fields=line.split()
        pairs.setdefault(int(seed),{})[int(arm)]=list(map(float,fields))

# Independent check against the five previously frozen native logs.
assert set(pairs)=={1709,1721,1723,1733,1741,*range(3101,3121)}
control=[p[1] for s,p in pairs.items() if s<3000]
assert sum(row[0] for row in control)==646
assert sum(row[0]+row[1] for row in control)==3491
assert sum(row[5] for row in control)==78

test=[p for s,p in pairs.items() if s>=3000]
for arm in (1,2,3):
    cols=list(zip(*(p[arm] for p in test)))
    print('HOLDOUT',arm,'wrong correct veto false_veto duplicate map_entries',
          [int(sum(c)) for c in cols[:-1]], 'planar RMSE (m)',
          sqrt(sum(x*x for x in cols[-1])/len(test)))
    print('Lower RMSE on',sum(p[arm][-1]<p[1][-1] for p in test),'of',len(test))
assert set(conflicts)==set(pairs)
print('Baseline proven minimum errors, conflicted returns, actual wrong among conflicted',
      [sum(col) for col in zip(*(r for s,r in conflicts.items() if s>=3000))])
