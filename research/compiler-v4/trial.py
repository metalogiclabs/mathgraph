import json,sys,hashlib,statistics,subprocess
import numpy as np
from time import perf_counter_ns as now
from pathlib import Path
from mgc4 import build,budget,pick,FEE,W
cc=sys.argv[1]
horizons=[10**6,10**8,10**9,10**10]
jobs=json.loads(Path('jobs.json').read_text())
reps=64
def example(job,img,r):
    name,n,m,raw=job
    if name=='av1':
        x=img.ravel()[r*320:r*320+W*n].copy()
        a=x.reshape(W,n).astype(np.int64)
        cols=[sum(a[:,i]*v for i,v in row) for row in raw]
        ref=np.clip((np.stack(cols,axis=1)+64)//128,0,255).astype(np.uint8)
    else:
        # Validate against literal pixel rectangles, independently of the compiler's corners.
        s=img.astype(np.int64).cumsum(0).cumsum(1)
        x=np.pad(s,((1,0),(1,0)))[r:].astype(np.int32)
        ref=np.zeros((m,W),dtype=np.int64)
        for j,rects in enumerate(raw):
            for u,v,w,h,c in rects:
                line=img[r+v:r+v+h].sum(0,dtype=np.int64)
                ref[j]+=c*np.convolve(line[u:],np.ones(w,dtype=np.int64),'valid')[:W]
        ref=ref.astype(np.int32)
    return x,np.empty_like(ref),ref

def measure(f,case):
    x,y,ref=case
    a,b=x.ctypes.data,y.ctypes.data
    start=now()
    f(a,b,reps)
    dt=now()-start
    assert np.array_equal(y,ref)
    return dt

def sample(fs,case,count):
    data=[[] for f in fs]
    for f in fs:measure(f,case)
    for t in range(count):
        for j in range(len(fs)):
            i=(t+j)%len(fs)
            data[i].append(measure(fs[i],case))
    return data

plans=[]
functions=[]
lean=['open V4']
pilot_image=np.load('fruits.npy')
for i,job in enumerate(jobs):
    t=now()
    base=build(job,0,cc,f'obj/m{i}_0')
    common=now()-t
    fs=[base]
    t=now()
    case=example(job,pilot_image,0)
    a=statistics.median(sample(fs,case,9)[0])
    works=[a*r//(W*reps) for r in horizons]
    ks=list(map(budget,works))
    costs=[now()-t]
    pilots=[a]
    for j in range(1,max(ks)+1):
        t=now()
        f=build(job,j,cc,f'obj/m{i}_{j}')
        fs.append(f)
        pilots.append(statistics.median(sample([f],case,9)[0]))
        costs.append(now()-t)
    decisions=[]
    for r,work,k in zip(horizons,works,ks):
        t=now()
        p=pick(k,pilots)
        fee=sum(costs[:k+1])+now()-t
        decisions.append([k,p,fee])
        b,c=(pilots[1:k+1]+[0,0])[:2]
        lean.append(f'example : budget {work} {FEE} = {k} ∧ pick {k} {a} {b} {c} = {p} := by decide')
    functions.append(fs)
    plans.append(dict(model=job[0],common=common,pilot=pilots,costs=costs,decisions=decisions))
prefix=Path(cc+'.plans')
prefix.write_text(json.dumps(plans))
print('locked',cc,hashlib.sha256(prefix.read_bytes()).hexdigest(),flush=True)
t=now()
proof=Path(cc+'.lean')
proof.write_text(Path('Policy.lean').read_text()+'\n'+'\n'.join(lean)+'\n')
subprocess.run(['lean',str(proof)],check=True)
verification=now()-t
print('verified',cc,len(lean)-1,verification,flush=True)
# Holdout images opened only after the full decision vector has been locked.
tests=[]
for name,r in [('building',8),('home',32)]:
    im=np.load(name+'.npy')
    tests.append([sample(fs,example(job,im,r),15) for job,fs in zip(jobs,functions)])
Path(cc+'.json').write_text(json.dumps(dict(test=tests,verification=verification,horizons=horizons)))
