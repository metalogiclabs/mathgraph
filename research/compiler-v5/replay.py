"""Independent retrospective rescoring, no native rerun or retuning."""
from pathlib import Path
from statistics import median
import json
archives=sorted(Path('receipts').glob('v5-*'))
assert len(archives)==8
for a in archives:
    def get(f):return json.loads((a/f).read_text())
    timing=get('timings.json')
    plans=get('plans.json')
    hs=get('horizons.json')
    assert sorted(hs)==sorted(list(range(4))*25)
    costs=[0]*4
    for i,p in enumerate(plans):
        h=hs[i]
        assert h==p['h']
        penalties=[x*(103 if k else 100) for k,x in enumerate(p['pilot'])]
        k=penalties.index(min(penalties))
        assert k==p['winner']
        def run(k):
            return sum(median(t[i][k]) for t in timing['test'])*[10**6,10**8,10**9,10**10][h]/32768
        d=run(0)+p['common']
        f=run(k)+sum(p['fees'])+p['common']
        decision,path,charge=p['decision']
        assert decision==(h>=2 and (timing['arm'] or (timing['cc']=='g++' and (p['model']=='av1' or h==3))))
        for j,x in enumerate([d,f,f if h>=2 else d,(f if decision else d)+charge]):
            costs[j]+=x
    costs[3]+=timing['loadtime']+int((a/'setup.ns').read_text())
    scores=list(map(float,next(s for s in (a/'result.stats').read_text().splitlines() if s.startswith('stats mixed')).split('seconds ')[1].split()[:4]))
    for j in (0,1,3):assert abs(costs[j]/1e9-scores[j])<1e-6
    print('verified',a.name,*(round(t/1e9,6) for t in costs),'reuse_only_vs_v5',round(costs[2]/costs[3],6))
