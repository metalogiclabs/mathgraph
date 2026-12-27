"""Construct three families of finite belief graphs. Only graphs go to solver."""
import json,random,secrets,subprocess,itertools,os
from pathlib import Path
seed=secrets.randbits(64)
r=random.Random(seed)
def grep(pattern,word):
    p=subprocess.run(['grep','-E','-q','--',pattern],input=word+'\n',text=True,env=dict(os.environ,LC_ALL='C'))
    assert p.returncode in (0,1)
    return int(p.returncode==0)

def case(domain,i):
    n=6 if domain!='robot' else 4
    if domain=='math':
        data=r.sample(list(itertools.product(range(-3,4),repeat=3)),n)
        def sign(w,x):
            a,b,c=data[w]
            return (a*x*x+b*x+c>0)-(a*x*x+b*x+c<0)
        obs=[[sign(w,x) for x in range(-3,4)] for w in range(n)]
        act=[[sign(w,4)] for w in range(n)]
    if domain=='software':
        patterns=r.sample(['^a','b$','ab','a+b','^b','^..$','a$','b.a','aa','bb','^a*b*$','^b+a+$','^a..','a.b','ba','^...$','^ab$','^a+$'],n)
        words=[''.join(p) for k in range(1,5) for p in itertools.product('ab',repeat=k)]
        samples=r.sample(words,11)
        data=[patterns,samples]
        table=[[grep(p,s) for s in samples] for p in patterns]
        obs=[row[:-2] for row in table]
        act=[[2*row[-2]+row[-1]] for row in table]
    if domain=='robot':
        # 5x5, relative start at 12. -1 denotes occupied.
        obs=[[r.choices([-1,0,1],[1,5,3])[0] if j!=12 else 0 for j in range(25)] for _ in range(n)]
        data=obs
        act=[[w] for w in range(n)]
    if i>=24:
        # Contract controls. Common action, incompatible twins, pairwise triangle.
        if i==24: act=[[w,90] for w in range(n)]
        if i>=25:
            obs=[obs[0][:] for _ in range(n)]
            act=[[w] for w in range(n)] if i==25 else [[w%3,(w+1)%3] for w in range(n)]
    costs=[1]*4 if domain=='robot' else [r.randint(1,5) for _ in obs[0]]
    states=[(tuple(range(n)),12 if domain=='robot' else 0)]
    ids={states[0]:0}
    g=[];names=[]
    for belief,p in states:
        common=sorted(set.intersection(*(set(act[w]) for w in belief)))
        moves=[];src=[]
        for q,c in enumerate(costs):
            j=q;dest=0
            if domain=='robot':
                dest=j=p+[-5,5,-1,1][q]
                if not 0<=j<25 or (q>=2 and j//5!=p//5) or any(obs[w][j]<0 for w in belief):continue
            groups={}
            for w in belief: groups.setdefault(obs[w][j],[]).append(w)
            children=[]
            for group in groups.values():
                key=(tuple(group),dest)
                if key not in ids:
                    ids[key]=len(states);states.append(key)
                children.append(ids[key])
            moves.append([c,children]);src.append(q)
        names.append(src)
        g.append([common,moves])
    return g,dict(domain=domain,i=i,obs=obs,act=act,data=data,costs=costs,states=states,names=names,hidden=r.randrange(n))
cases=[case(d,i) for d in ['math','software','robot'] for i in range(27)]
r.shuffle(cases)
with open('graphs','w') as f:
    for g,_ in cases:print(json.dumps(g),file=f)
Path('key.json').write_text(json.dumps([seed,[m for _,m in cases]]))
