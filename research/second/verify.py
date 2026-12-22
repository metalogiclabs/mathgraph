import itertools,json,random
from pathlib import Path
from isolate import cold
from acquire import native
def reference(w,l,r):
    for a in w:
        if a=='0':r='q'+r
        elif a=='1':l=l[:-1]
        elif a=='2':l+='j'
        elif a=='3':r=r[1:]
        elif a=='4':r='m'+r
        elif a=='5':l+='v'
    return l,r

def decode(state,maps,l,r):
    start=[l[::-1],r]
    seen=set()
    for s,f in zip(state,maps,strict=True):
        # The meaning of local operations is available only in this audit.
        idx=0 if f[1]=='2' else 1
        assert idx not in seen and f[1 if idx==0 else 3]=='2'
        seen.add(idx)
        colors={f[i]:v for i,v in ([(2,'j'),(5,'v')] if idx==0 else [(0,'q'),(4,'m')])}
        assert set(colors)=={'0','1'}
        rest=s.lstrip('2')
        start[idx]=''.join(colors[x] for x in rest[::-1])+start[idx][len(s)-len(rest):]
    assert len(seen)==2
    return start[0][::-1],start[1]
rng=random.Random(20261222)
words=[''.join(w) for n in (3,4) for w in itertools.product('012345',repeat=n)]
words+=[''.join(rng.choices('012345',k=n)) for n in (7,19,47,96) for _ in range(256)]
m=json.loads(Path('pathChild.json').read_text())
maps=json.load(open('results.json'))['path']['maps']
states=json.loads(cold(['child.py','vm.py'],json.dumps([m,words])))
assert len(states)==len(words)
contexts=[('',''),('ab','XYZ'),('A'*100,'B'*100)]
trials=0
for w,s in zip(words,states):
    for l,r in contexts:
        result=decode(s,maps,l,r)
        assert result==reference(w,l,r)==native(w,l,r),(w,l,r,s,result)
        trials+=1
print('cold words',len(words),'native checks',trials)
# Remove one channel, or substitute raw history, strictly lose observational equality.
from acquire import probes
probe=probes()
raw=json.load(open('observations.json'))
outputs=json.loads(cold(['child.py','vm.py'],json.dumps([m,probe])))
def error(xs):
    return sum((raw[i]==raw[j])!=(xs[i]==xs[j]) for i in range(len(xs)) for j in range(i))
assert error(outputs)==0 and error(probe)>0
for i in range(len(maps)):
    lost=error([s[:i]+s[i+1:] for s in outputs])
    assert lost>0
    print('removed channel',i,'pair errors',lost)
print('raw history pair errors',error(probe))
