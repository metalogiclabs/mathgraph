"""Independent accounting on saved traces only. No native recompilation."""
from pathlib import Path
import json
folders=sorted(Path('receipts').glob('v7-*'))
assert len(folders)==8
panels={}
for f in folders:
    t=json.loads((f/'trace.json').read_text())
    panel=f.name.split('-')[1]
    events=t['events']
    assert len(events)==88
    structural=(t['digest'],[[i,k,x['v7'][0],x['raw'][0],x['whole'][0]] for i,k,x in events])
    assert panels.setdefault(panel,structural)==structural
    assert t['proof']==int((f/'proof.ns').read_text())
    kinds=['whole','raw','v7','generic']
    totals=[]
    for k in kinds:
        build=sum(x[k][1] for _,_,x in events)
        runtime=sum(sum(x[k][2]) for _,_,x in events)
        totals.append((t['host']+build+runtime)/1e9)
    totals.append(totals[2]+t['proof']/1e9)
    original=next(l for l in (f/'stats.log').read_text().splitlines() if l.startswith('stats all '))
    vals=original.split()
    assert all(abs(x-float(y))<1e-6 for x,y in zip(totals,vals[3:7]+[vals[-1]],strict=True))
    for i,k,x in events:
        math,native,build=x['v7'][0]
        if k in ('repeat','rewrite','revert','restore','permute'):assert [math,native,build]==[0,0,0]
        if k=='target':assert math==0 and native>0
        if k in ('edit','shift','slide','coefficient'):assert max(math,native)<=1
        if k=='coefficient':assert x['whole'][0][1]==1
    print('verified',f.name,*[round(v,6) for v in totals])
assert len(panels)==2 and panels['0'][0]!=panels['1'][0]
