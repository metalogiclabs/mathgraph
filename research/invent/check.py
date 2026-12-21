import json,sys,itertools,random
from pathlib import Path
from invent import update
from native import readers,evaluate
from math import factorial

def exact(ops,w):
    def point(x,y):
        for i in reversed(w):
            a,b,c,d,u,v=ops[i]
            x,y=a*x+c*y+u,b*x+d*y+v
        return x,y
    return tuple(point(*p) for p in [(0,0),(1,0),(0,1)])
def matrix(ops,w):
    (x,y),(a,b),(c,d)=exact(ops,w)
    return (a-x,b-y,c-x,d-y,x,y)
def orders(ops,words):
    # Independent test of every symbol ordering, including all raw orders.
    for perm in itertools.permutations(words):
        pairs=[[exact(ops,a+b) for b in perm] for a in perm]
        if all(pairs[i][j] in set(sum(pairs[:i],[])) for i in range(len(perm)) for j in range(i)):
            yield perm

def audit(ops,m,fn):
    gen=m['ops']
    for b,a,c,d in m['laws']:
        assert c<b and exact(ops,gen[b]+gen[a])==exact(ops,gen[c]+gen[d])
    assert len({(b,a) for b,a,c,d in m['laws'] if a<b})==len(gen)*(len(gen)-1)//2
    abl=[]
    for i,g in enumerate(gen):
        if len(g)>1:
            abl.append(sum(1 for _ in orders(ops,gen[:i]+gen[i+1:])))
    rng=random.Random(20261222)
    words=itertools.chain.from_iterable(itertools.product(range(len(ops)),repeat=i) for i in range(9))
    count=0
    for w in itertools.chain(words,(tuple(rng.choices(range(len(ops)),k=64)) for _ in range(128))):
        state=[0]*len(gen)
        for a in w:state=update(m,state,a)
        reconstructed=sum((g*n for g,n in zip(gen,state)),[])
        assert sum(state)==len(w)
        assert exact(ops,reconstructed)==exact(ops,w)
        assert matrix(ops,w)==fn(w)==fn(tuple(reconstructed))
        count+=1
    return count,abl
def main(path):
    data=json.load(open(path))
    for name,mul in readers().items():
        a=json.load(open('actions.json'))[name]
        assert not list(orders(a,[[i] for i in range(len(a))]))
        m=data[name]['learned']
        print(name,'UNKNOWN' if not m else audit(a,m,evaluate(mul,a)),flush=True)
if __name__=='__main__':main(sys.argv[1])
