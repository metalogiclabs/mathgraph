from cold import ask,teach
import json,math
from pathlib import Path
from fractions import Fraction as Q
from native import value
for name,keys in json.load(open('schedule.json')).items():
    d=json.load(open(name+'.json'))
    xs=d['xs']
    assert xs==[n for n in range(1,46) if n not in keys]
    outputs=ask(d['program'],xs)
    assert list(map(str,outputs))==d['ys']
    matches=0
    for n,y in zip(xs,outputs,strict=True):
        truth=value(name,n)
        independent={'tensor':(n+1)*(n+2)*(n+3),'distance':math.comb(n,2),'features':math.comb(n+5,5),'negative':math.factorial(n)}[name]
        assert independent==truth
        matches+=int(y==truth)
    print(name,'checks',matches,len(xs),flush=True)
    if name=='negative':assert matches<len(xs)
    else:assert matches==len(xs)
p=json.load(open('seed.json'))
c=teach(p,2,4)
d=teach(c,5,25)
assert ask(d,[2,5])==[4,25]
# Keep learned prediction intact, restore old generator body.
c[4:6]=p[4:6]
assert ask(c,[2])==[4] and ask(teach(c,5,25),[2])!=[4]
print('generator ablation loses retained example')
