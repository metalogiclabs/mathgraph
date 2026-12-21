"""No learner imports. Check structural dominance by partition containment."""
import hashlib,json,itertools,statistics
from pathlib import Path

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

def cell(m,p,n):
    while n>=m+p:n-=p
    return n

def entails(a,b):
    # The canonical sequence of a's context IDs must obey b's equalities.
    m,p=b
    return all(cell(*a,n)==cell(*a,n+p) for n in range(m,max(m,a[0])+a[1]))
laws=[(i,k-i) for k in range(1,17) for i in range(k)]
dom={a:{b for b in laws if b!=a and entails(a,b)} for a in laws}
trials=json.loads(Path('trials.json').read_text())
log=Path('trial.log').read_text().splitlines()
assert len(trials)==136
assert {(t['lag'],t['period']) for t in trials}==set(laws)
counts=[]
sizes=[]
multi=0
for j,t in enumerate(trials):
    delay,p=t['lag'],t['period']
    assert digest([t['salt'],delay,p])==t['commit']
    obs={int(i):v for i,v in t['observations'].items()}
    assert log[1+3*j:4+3*j]==['commit '+t['commit'],'prediction '+t['prediction']+' '+str(len(obs)),f"reveal {delay} {p} {t['salt']} {4096-len(obs)}"]
    actual=[i>=delay and (i-delay)%p==0 for i in range(4096)]
    assert all(actual[i]==b for i,b in obs.items())
    assert digest([x for i,x in enumerate(actual) if i not in obs])==t['prediction']
    fit=set()
    for a in laws:
        mapping={(cell(*a,i),v) for i,v in obs.items()}
        if len(mapping)==len({i for i,v in mapping}):
            fit.add(a)
            assert len(mapping)==sum(a)
            labels=dict(mapping)
            assert all(labels[cell(*a,i)]==actual[i] for i in range(272))
    frontier={a for a in fit if not dom[a]&fit}
    r=t['result']
    assert frontier==set(map(tuple,r['weakest'])) and len(fit)==r['compatible']
    assert [r['values'][cell(*r['representative'],i)] for i in range(272)]==actual[:272]
    counts.append(len(obs))
    sizes.append(len(frontier))
    multi+=len(frontier)>1
print('trials',len(counts),'queries',sum(counts),min(counts),max(counts),'held out',4096*len(counts)-sum(counts))
print('frontier sizes',min(sizes),max(sizes),'multiple',multi)
