"""Independent replay of the original event receipts, with no engine imports."""
import json,hashlib
from pathlib import Path
from statistics import median
root=Path('receipts')
folders=sorted(root.glob('v8-*'))
assert len(folders)==8
panels={}
rows=[]
for folder in folders:
    def read(f):return json.loads((folder/f).read_text())
    events=read('events.json')
    data=read('trace.json')
    assert read('policy.json')==json.loads(Path('policy.json').read_text())
    panel=folder.name.split('-')[1]
    evidence=(events,data['digest'])
    assert panels.setdefault(panel,evidence)==evidence
    assert int((folder/'proof.ns').read_text())==data['proof']
    generic,build,native,value,limit=read('policy.json')[data['key']]
    def cost(n):
        return sum((128//d)*(generic*min(d,n)+(build+min(native,generic)*(d-n) if d>n else 0))
                   for d in [1,2,4,8,16,32,64,128])
    assert cost(limit)==value==min(map(cost,range(129)))
    freq=[0]*16
    winners={}
    arms=['generic','whole','rows','v8']
    net=[0]*16
    totals=[data['host']+data['init'][a] for a in arms]
    totals[3]+=data['load']
    for event,timing in zip(events,data['logs'],strict=True):
        i=event[0]
        freq[i]+=1
        action,w,*rest=timing['v8'][2]
        if i in winners:assert action=='remember' and winners[i]==w
        elif freq[i]<=limit:assert action=='compute' and w==0
        else:
            assert action=='discover' and freq[i]==limit+1
            assert w==min(range(3),key=lambda j:median(rest[0][j]))
            winners[i]=w
        for j,a in enumerate(arms):totals[j]+=sum(timing[a][:2])
        net[i]+=sum(timing['generic'][:2])-sum(timing['v8'][:2])
    assert min(freq)>0 and max(freq)<=128
    totals.append(totals[3]+data['proof'])
    reported=(folder/'stats.log').read_text().split(' ns ')[1].split(' ratios')[0]
    assert list(map(int,reported.split()))==totals
    print('verified',folder.name,len(events),len(winners),sum(net[i]>0 for i in winners),*totals)
    rows.append(dict(name=folder.name,counts=freq,selected=winners,generic_minus_v8_ns=net,totals=totals))
assert len(panels)==2
Path('replay.json').write_text(json.dumps(rows))
