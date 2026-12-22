import json,itertools
from learn import learn,words
from vm import execute
from tasks import reference,tasks
from copy import deepcopy

# Observational equality at one step is insufficient if future substitution fails.
bad=[w.endswith('01') for w in words(2,6)]
assert learn(2,bad) is None

def access(g):
    queue=[(0,'')]
    seen={0}
    for q,w in queue:
        for c,(_,dest) in g['rules'][q]['next'].items():
            yield q,c,w+c
            if dest not in seen:
                seen.add(dest)
                queue.append((dest,w+c))
    assert len(seen)==len(g['rules'])
for name in tasks:
    m=json.load(open(name+'.json'))
    checked=0
    for k,t in enumerate([m['grammar']]+m['updates']):
        for q,c,w in access(t):
            short=w if k==0 else w+str(k-1)
            old=execute(m,short)
            assert reference(name,short)==reference(name,old)
            broken=deepcopy(m)
            target=broken['grammar'] if k==0 else broken['updates'][k-1]
            del target['rules'][q]['next'][c]
            try:execute(broken,short)
            except ValueError:checked+=1
            else:raise AssertionError((q,c,k,w))
    print(name,'causal deletions',checked)
    # Compare the two one-step histories that force distinct productions.
    a,b=('0','2') if name=='path' else ('0','3')
    c='2' if name=='path' else '1'
    assert execute(m,a+c)!=a+c and execute(m,b+c)==b+c
    # Every binary word on two unaffected actions is its own representative.
    for n in range(12):
        for z in itertools.product('01' if name=='path' else '03',repeat=n):
            w=''.join(z)
            assert execute(m,w)==w
