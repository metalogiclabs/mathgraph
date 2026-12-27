import secrets,random,json,sys
from pathlib import Path
from domains import adapter
seed=int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(64)
r=random.Random(seed)
cases=[]
for i in range(24):
    cases.append(dict(domain='math',offset=[r.randint(-4,4) for _ in range(5)],prime=r.choice([37,41,43,47]),target=r.randint(32,36)))
    tokens=['00','11','01','10','0.1','1.0','^01','^10','00$','11$','^0+1','^1+0','0{3}','1{3}','^0..1','^1..0','0..0$','1..1$']
    cases.append(dict(domain='software',tokens=r.sample(tokens,5),target=bin(r.randrange(32,64))[3:]))
    e=2+i%2
    cells=[[x,y] for x in range(e+1) for y in range(e+1) if 0<x+y<2*e]
    cases.append(dict(domain='robot',end=e,cells=r.sample(cells,5)))
r.shuffle(cases)
key=[]
for d in cases:
    b=d['base']=r.randrange(32)
    read,goal=adapter(d)
    compatible=[w for w in range(32) if all(read(w,p)==read(b,p) for p in '01')]
    key.append(r.choice(compatible))
Path('public.json').write_text(json.dumps(cases))
Path('secret.json').write_text(json.dumps([seed,key]))
