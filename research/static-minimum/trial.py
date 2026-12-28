"""Frozen retrospective transfer. Development 13–24, test 25–46.
Minimum bit count, then predicate count, worst WAPE and lexical order.
Candidate levels 0.0001 grid, 0 to 0.2. All comparisons exact."""
import io,zipfile,urllib.request,hashlib,json,itertools
from fractions import Fraction as F
from pathlib import Path
files=["apcsf_10x7_static_kt0827.txt","apcsf_11x3.8_static_kt0542.txt","apcsf_11x4.7_static_pg0526.txt","apcsf_11x7_static_kt0632.txt","apcsp_7x6_static_2930cm.txt","apcsp_7x9_static_2897cm.txt","apcsp_8x4_static_2681rd.txt","apcsp_8x5_static_2687rd.txt","apcsp_8x6_static_2696rd.txt","apcsp_8x7_static_2704rd.txt","apcsp_8x8_static_2712rd.txt","apcsp_8x9_static_2720rd.txt","apcsp_8x10_static_2731rd.txt","apcsp_9x6_static_2532rd.txt","apcsp_9x7_static_kt1009.txt","apcsp_9x8_static_2530rd.txt","apcsp_9x9_static_2504rd.txt","apcsp_9x10_static_2513rd.txt","apcsp_10x3_static_2643rd.txt","apcsp_10x4_static_2644rd.txt","apcsp_10x5_static_2651rd.txt","apcsp_10x6_static_pg0802.txt","apcsp_10x7_static_2654rd.txt","apcsp_10x8_static_pg0794.txt","apcsp_10x9_static_2664rd.txt","apcsp_10x10_static_2665rd.txt","apcsp_11x3_static_3015ja.txt","apcsp_11x4_static_kt0503.txt","apcsp_11x5_static_rd0496.txt","apcsp_11x6_static_rd0488.txt","apcsp_11x7_static_kt0473.txt","apcsp_11x8_static_pg0616.txt","apcsp_11x9_static_pg0624.txt","apcsp_14x13_static_jb1048.txt"]
blob=urllib.request.urlopen('https://m-selig.ae.illinois.edu/props/download/UIUC-propDB.zip',timeout=120).read()
assert hashlib.sha256(blob).hexdigest()=='089b66db10391b9a3ad53aac1b95fa63d24bb7130f0dc1e6a4e7d971c5645995'
z=zipfile.ZipFile(io.BytesIO(blob))
def read(name):
    raw=z.read('UIUC-propDB/volume-1/data/'+name).decode().strip().splitlines()
    assert raw[0].lower().split()[:2]==['rpm','ct']
    v=[F(x.split()[1])*10000 for x in raw[1:] if x.strip()]
    assert all(a>0 and a.denominator==1 for a in v)
    return list(map(int,v))
def features(name):
    family,size=name.split('_')[:2]
    d,p=map(F,size.split('x'))
    return (int(family=='apcsf'),p/d,p,d)
train=list(map(read,files[:12]))
X=list(map(features,files))
def loss(v,c):return F(sum(abs(x-c) for x in v),sum(v))
L=[[loss(v,c) for c in range(2001)] for v in train]
def solve(ids):
    return min((max(L[i][c] for i in ids),c) for c in range(2001))
def test(x,rule):return all((x[j]>=t)==sign for j,t,sign in rule)
terms=[(j,t,sign) for j in range(4) for t in sorted(set(x[j] for x in X[:12]))[1:] for sign in (False,True)]
cache={}
def group(idx):
    if idx not in cache:cache[idx]=solve(idx)
    return cache[idx]
for k in range(3):
    options=[]
    for rule in itertools.combinations(terms,k):
        if len(set(j for j,t,b in rule))!=k:continue
        groups=[tuple(i for i,x in enumerate(X[:12]) if test(x,rule)==b) for b in (False,True)]
        if k and not all(groups):continue
        fits=[group(g) if g else (F(0),0) for g in groups]
        options.append((max(e for e,c in fits),rule,[c for e,c in fits]))
    worst,rule,levels=min(options)
    print('RESULT',k,len(options),float(worst),rule,levels)
    if worst<=F(1,5):break
assert worst<=F(1,5)
pred=[levels[int(test(x,rule))] for x in X]
# Freeze a continuous comparator before accessing test CT, by family.
def linear(x):
    a=[(u[1],F(sum(v),len(v))) for u,v in zip(X,train) if u[0]==x[0]]
    mx,my=[sum(t)/len(t) for t in zip(*a)]
    return my+(x[1]-mx)*sum((u-mx)*(v-my) for u,v in a)/sum((u-mx)**2 for u,v in a)
lin=list(map(linear,X))
Path('frozen.json').write_text(json.dumps([files,pred,list(map(str,lin)),str(rule)]))
print('RESULT frozen',hashlib.sha256(Path('frozen.json').read_bytes()).hexdigest(),flush=True)
held=list(map(read,files[12:]))
for tag,model in [('minimal',pred),('linear',lin)]:
    for label,data,values in [('dev',train,model[:12]),('test',held,model[12:])]:
        errors=[loss(v,c) for v,c in zip(data,values)]
        print('RESULT',tag,label,sum(map(len,data)),sum(e<=F(1,5) for e in errors),float(sum(e*sum(v) for v,e in zip(data,errors))/sum(map(sum,data))),[i+1 for i,e in enumerate(errors) if e>F(1,5)])
Path('scores.json').write_text(json.dumps([[n,float(loss(v,c)),float(loss(v,l))] for n,v,c,l in zip(files,train+held,pred,lin)]))
