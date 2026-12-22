from cold import ask,teach,invoke
from native import value
import json,hashlib
from pathlib import Path
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
for name,keys in json.load(open('schedule.json')).items():
    p=json.load(open('seed.json'))
    labels=[]
    chain=[]
    for i,k in enumerate(keys):
        y=value(name,k)
        labels.append(y)
        child=teach(p,k,y)
        assert child[4]!=p[4] and child[5]!=p[5]
        assert child[:2]==p[:2] and child[6:]==p[6:]
        assert ask(child,keys[:i+1])==labels
        chain.append([k,y,digest(child),digest(child[4])])
        p=child
    invoke(p,1,[[keys[0],-99]],refusal=True)
    xs=[n for n in range(1,46) if n not in keys]
    outputs=list(map(str,ask(p,xs)))
    Path(name+'.json').write_text(json.dumps(dict(chain=chain,program=p,xs=xs,ys=outputs),sort_keys=True))
    print(name,len(chain),len(xs),flush=True)
