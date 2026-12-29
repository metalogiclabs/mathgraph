"""Qualification only. Nothing feeds back into code generation."""
from pathlib import Path
from statistics import median
from collections import defaultdict
from fractions import Fraction
import hashlib,subprocess,secrets,sys,math,json,random,os,time
plans=json.loads(Path('plans.json').read_text())
def oracle(name,x):
    if name=='kernel':return x%32<=x//32
    if name=='yaml':return x in [33,34,35,37,38,39,42,44,45,58,62,63,64,91,93,96,123,124,125]
    if name=='pkc':return 128<=x<=767
    if name=='spacecraft':
        a=math.cos((x%32-16)/8)*math.cos((x//32-16)/16)
        assert abs(a-.6)>1e-12
        return a>=.6
    if name=='robotics':return 1<=(x-512)%360<=180
    if name=='coprime':return all(x%p for p in (2,3,5,7))
    if name=='sysml':
        n=2**54+x
        return float(Fraction(n,16))==float(Fraction(n+1,16))
    raise ValueError(name)
raw={}
for name,p in plans.items():
    a=Path(name+'.raw').read_bytes()
    raw[name]=a
    expected=bytes(oracle(name,x) for x in range(1024))
    assert a==expected,(name,sum(a),sum(expected))
    assert all(a[i]!=a[j] and (i^j).bit_count()==1 for i,j in p['witnesses'])
    assert sum(i^j for i,j in p['witnesses'])==p['essential']
    assert all(a[x]==a[x&p['essential']] for x in range(1024))
digest=hashlib.sha256(b''.join(raw[n] for n in sorted(raw))).hexdigest()
print('digest',digest,flush=True)
seed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print('seed',seed,flush=True)
Path('seed').write_text(seed)
r=random.Random(seed)
report=[]
for mode in ['uniform','hot']:
    xs=[r.randrange(1024) if mode=='uniform' or r.random()<.1 else r.randrange(16) for _ in range(32768)]
    Path('input').write_text(' '.join(map(str,xs)))
    logs=''
    for binary in ['logic','dynamics','rational']:
        logs+=subprocess.check_output(['./'+binary,'bench'],text=True)
    Path(mode+'.log').write_text(logs)
    times=defaultdict(dict)
    sums={n:sum(raw[n][x] for x in xs) for n in raw}
    for line in logs.splitlines():
        name,method,j,ns,reps,result=line.split()
        assert sums[name]*int(reps)==int(result)
        times[name,int(method)][int(j)]=int(ns)/int(reps)/len(xs)
    for name in plans:
        assert Path(name+'.out').read_bytes()==raw[name],name
        a,b,c=[[times[name,i][j] for j in range(1,12)] for i in range(3)]
        wins=sum(x>y for x,y in zip(a,c))
        row=[mode,name,*[round(median(v),3) for v in (a,b,c)],round(median(a)/median(c),3),round(median(b)/median(c),3),wins]
        print('bench',*row,flush=True)
        report.append(row)
Path('report.json').write_text(json.dumps(report))
print('verified',len(raw)*1024,'byte-identical answers')
