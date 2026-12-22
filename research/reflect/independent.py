"""Independent direct Lagrange baseline and all-stage structural verification."""
from fractions import Fraction
from math import prod
from pathlib import Path
from hashlib import sha256
import json
from vm import run

def digest(x):return sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def lit(q):return ['q',str(q)]
def score(keys,values,z):
    return sum(v*prod(Fraction(z-u,k-u) for u in keys if u!=k)
               for k,v in zip(keys,values,strict=True))

assert json.load(open('rules.json'))==[['-','a',['*','b',['/',['-','c','e'],'d']]],['*','b',['-','z','x']]]
total=0
for name,keys in json.load(open('schedule.json')).items():
    data=json.load(open(name+'.json'))
    labels=[]
    p=json.load(open('seed.json'))
    static=p[:2]+p[6:]
    assert len(keys)==len(data['chain'])
    for i,(x,y,h,g) in enumerate(data['chain']):
        assert keys[i]==x
        child=run(p[1],p,[lit(x),lit(y)])
        assert child[:2]+child[6:]==static
        assert digest(child)==h and digest(child[4])==g
        # The generated predictor and generated updater both have executing semantics.
        labels.append(y)
        for z in range(-4,46):
            pred=run(child[0],child,[lit(z)])
            assert pred==lit(score(keys[:i+1],labels,z))
            total+=1
        p=child
    assert data['program']==p
print(total,'intermediate queries tied the direct interpolation baseline')
