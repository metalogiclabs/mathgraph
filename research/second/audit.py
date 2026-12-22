import json,itertools
from pathlib import Path
from vm import execute
def get(f):return json.loads(Path(f+'.json').read_text())
g=get('path')
child=get('pathChild')
assert g['direction']==child['direction']==1 and child['start']==['','']
assert child['grammar']==g['grammar']
assert child['actions']==[[g['updates'][int(x)] for x in pair] for pair in zip('033213','320331')]
assert 'learn.py' not in {p.name for p in Path('.').iterdir()}
ids=get('observations')
def kernel(row):
    return sum(1<<(i*43+j) for i in range(43) for j in range(i) if row[i]==row[j])
ref=kernel(ids)
for name in ['path','text']:
    m=get(name)
    alphabet=range(len(m['updates']))
    E={t:execute(m,''.join(map(str,t))) for k in range(3) for t in itertools.product(alphabet,repeat=k)}
    feasible=set()
    for f in itertools.product(alphabet,repeat=6):
        row=[E[t] for k in range(3) for t in itertools.product(f,repeat=k)]
        if len(set(zip(ids,row)))==len(set(ids)):feasible.add(kernel(row))
    assert ref not in feasible
    count=sum((a&b)==ref for a,b in itertools.combinations(feasible,2))
    assert (len(feasible),count)==((5,1) if name=='path' else (0,0))
    print(name,len(feasible),'partitions',count,'separating pairs')
