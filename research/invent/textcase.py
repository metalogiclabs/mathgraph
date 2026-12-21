from native import opaque
from expand import extend
from invent import induce,update
from pathlib import Path
import itertools,json,sys,random

def edit(w,s):
    for a in w:
        s=s.translate(str.maketrans('ab','ba')) if a else s.replace('a','ac')
    return s

def obs(w):
    return tuple(edit(w,x) for x in 'abc')

if sys.argv[1]=='learn':
    assert induce(2,opaque(obs),False) is None
    learned=extend(2,opaque(obs))
    Path('text.json').write_text(json.dumps(learned,sort_keys=True))
    print(learned)
else:
    learned=json.load(open('text.json'))
    assert learned
    for b,a,c,d in learned['laws']:
        op=learned['ops']
        assert c<b and obs(op[b]+op[a])==obs(op[c]+op[d])
    rng=random.Random(20261222)
    total=0
    for w in itertools.chain(itertools.chain.from_iterable(itertools.product(range(2),repeat=i) for i in range(11)),(tuple(rng.choices(range(2),k=96)) for _ in range(128))):
        state=[0]*len(learned['ops'])
        for x in w:state=update(learned,state,x)
        reduced=sum((o*n for o,n in zip(learned['ops'],state)),[])
        s=''.join(rng.choices('abc',k=57))
        assert obs(w)==obs(reduced) and edit(w,s)==edit(reduced,s)
        total+=1
    print(total,'text checks')
