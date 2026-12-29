"""Independent unbounded-integer evaluator and timing summary."""
import json,struct,random,sys,subprocess,hashlib
from pathlib import Path
from statistics import median
jobs=json.loads(Path('jobs.json').read_text())
plans=json.loads(Path('plans.json').read_text())
hand={'box_delta','tent_delta','dispersion','haar_energy','oriented_area'}
if len(sys.argv)==1:
    with open('list.h','w') as out:
        print('static Job jobs[]={',file=out)
        for name,doc in jobs.items():
            n=doc['inputs']
            def entry(k):return f'run<{n},{k}_{name}>'
            print('{"'+name+'",'+str(n)+','+entry('ref')+','+entry('mg')+','+(entry('hand') if name in hand else 'nullptr')+'},',file=out)
        print('};',file=out)
    sys.exit()
binary=sys.argv[1]
seed=Path('seed').read_text()
rng=random.Random(seed)
mask=(1<<64)-1
def reference(doc,x):
    v=[]
    for op,a,*tail in doc['nodes']:
        if op=='k':val=a
        elif op=='x':val=x[a]
        else:
            l,r=v[a],v[tail[0]]
            if op=='+':val=l+r
            elif op=='-':val=l-r
            elif op=='*':val=l*r
            else:raise ValueError(op)
        v.append(val)
    return v[doc['roots'][0]] & mask
digest=hashlib.sha256()
for name,doc in jobs.items():
    n=doc['inputs']
    edge=[0,1,2,mask,mask-1,1<<63,(1<<63)-1,0x5555555555555555]
    cases=[[z]*n for z in edge]+[[rng.choice(edge) if j<512 else rng.getrandbits(64) for _ in range(n)] for j in range(4088)]
    data=b''.join(struct.pack('<'+'Q'*n,*xs) for xs in cases)
    result=subprocess.check_output(['./'+binary,'0',name],input=data)
    assert len(result)==24*len(cases)
    for x,outputs in zip(cases,struct.iter_unpack('<QQQ',result),strict=True):
        assert outputs==(reference(doc,x),)*3,(name,outputs)
    digest.update(result)
print('verified',binary,len(jobs)*4096,digest.hexdigest())
logs=subprocess.check_output(['./'+binary,str(rng.getrandbits(64))],text=True)
Path(binary+'.log').write_text(logs)
stats={}
for row in logs.splitlines():
    name,m,i,k,ns=row.split()
    if int(i):stats.setdefault((name,int(m),int(k)),[]).append(int(ns))
for name in jobs:
    for m in range(2):
        before,after=[stats[name,m,k] for k in (0,1)]
        assert len(before)==len(after)==12
        direct=stats.get((name,m,2))
        print('bench',binary,name,['hot','stream'][m],
            round(median(before)/262144,4),round(median(after)/262144,4),
            round(median(before)/median(after),4),sum(a>b for a,b in zip(before,after)),
            round(median(direct)/median(after),4) if direct else '-')
