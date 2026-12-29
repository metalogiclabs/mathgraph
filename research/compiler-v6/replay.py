"""Rescore sealed mixed and counted trials without the generator or JS scorer."""
from pathlib import Path
from statistics import median
import json
folders=sorted(Path('receipts').glob('v6-*'))
assert len(folders)==8
for r in folders:
    def get(name):return json.loads((r/name).read_text())
    plans=get('plans.json')
    test=get('timings.json')
    results=(r/'result.stats').read_text().splitlines()
    setup=int((r/'setup.ns').read_text())
    counted=get('counted.json')
    for scenario in ('mixed','counted'):
        changes=[]
        rule=0
        target=test['loadtime']
        use_rule=use_target=False
        for i,p in enumerate(plans):
            if scenario=='counted' and i!=counted['i']:continue
            h=p['h'] if scenario=='mixed' else 2
            action,_,fee,base,simple=p['decision'] if scenario=='mixed' else p['uniform'][2]
            assert base==(h>=2)
            assert action==(h>=2 and (test['arm'] or (h==3 if test['cc']=='clang++' else p['model']=='av1')))
            assert p['winner']==min(range(3),key=lambda j:p['pilot'][j]*(103 if j else 100))
            if scenario=='mixed':
                d,f=[sum(median(t[i][j]) for t in test['test'])*[10**6,10**8,10**9,10**10][h]/32768 for j in (0,p['winner'])]
            else:
                d,f=[sum(ns for k,_,ns in counted['data'] if k==j) for j in (0,1)]
                for j in (0,1):assert sum(n for k,n,_ in counted['data'] if k==j)*256==10**9
                if not p['winner']:d=f=(d+f)/2
            f+=sum(p['fees'])
            if action!=base:
                assert not action and base
                changes.append((p['winner'],f-d,sum(p['fees'])))
            target+=p['common']+fee+(f if action else d)
            rule+=p['common']+simple+(f if base else d)
            use_rule|=bool(base)
            use_target|=bool(action)
        rule+=use_rule*test['pilotcost']
        target+=use_target*test['pilotcost']
        row=next(x for x in results if x.startswith('stats '+scenario+' '))
        fields=row.split('seconds ')[1].split()
        for measured,original in zip((rule,target,target+setup),fields[2:5]):
            assert abs(measured-float(original)*1e9)<10
        print('summary',r.name,scenario,len(changes),sum(x[0]==0 for x in changes),sum(x[1]>0 for x in changes),sum(x[1] for x in changes)/1e9,sum(x[2] for x in changes)/1e9)
        print('verified',r.name,scenario,round(rule/1e9,7),round(target/1e9,7),round((target+setup)/1e9,7))
