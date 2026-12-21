import json,copy
from pathlib import Path
from oracle import compare
from trial import tasks
data=json.load(open('models.json'))
assert json.loads(Path('fitted.json').read_text())==[[tag,{k:v for k,v in d.items() if k!='queries'}] for tag,d in data]
count=0
for (name,rx),(tag,d) in zip(tasks('archive'),data,strict=True):
    assert name==tag
    syms=''.join(g[0] for g in d['groups'])
    for i,w in enumerate(d['access']):
        m=copy.deepcopy(d['model'])
        m[i][0]^=1
        bad,_=compare(d['ref'],m,syms)
        assert bad is not None
        q=0
        for c in bad:q=m[q][1][syms.index(c)]
        assert m[q][0]!=bool(rx.fullmatch(bad))
        count+=1
print(count,'output flips detected with native counterexamples')
