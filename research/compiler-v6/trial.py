"""Run primary deployment first. Fill in skipped counterfactuals only after sealing it."""
import sys,platform,json,hashlib,statistics
from pathlib import Path
from time import perf_counter_ns as now
sys.path.insert(0,'../compiler-v4')
# Reuse the original V4 oracle, native driver and timing protocol unchanged.
exec(Path('../compiler-v4/trial.py').read_text().split('plans=[]')[0])

arm=platform.machine()=='aarch64'
hs=json.loads(Path('horizons.json').read_text())
t=now()
policy=json.loads(Path('policy.json').read_text())
loadtime=now()-t
def gate(h,job):
    t=policy
    trace=[]
    while isinstance(t,list):
        i=t[0]
        v=(h//2 if i==0 else int(arm) if i==1 else int(cc=='clang++') if i==2
           else int(job[0]!='av1') if i==3 else h%2)
        trace.append([i,v])
        t=t[1+v]
    return [t,trace]
def timed(h,job):
    t=now()
    rule=int(h>=2)
    basic=now()-t
    t=now()
    action,path=gate(h,job)
    return [action,path,now()-t,rule,basic]

functions=[]
plans=[]
t=now()
pilot=np.load('fruits.npy')
pilotcost=now()-t
def search(i):
    job=jobs[i]
    fs=functions[i]
    t=now()
    case=example(job,pilot,0)
    ps=[statistics.median(sample(fs,case,9)[0])]
    fees=[now()-t]
    for j in (1,2):
        t=now()
        f=build(job,j,cc,f'obj/m{i}_{j}')
        fs.append(f)
        ps.append(statistics.median(sample([f],case,9)[0]))
        fees.append(now()-t)
    t=now()
    winner=pick(2,ps)
    fees[2]+=now()-t
    plans[i].update(pilot=ps,fees=fees,winner=winner)
for i,(job,h) in enumerate(zip(jobs,hs)):
    t=now()
    f=build(job,0,cc,f'obj/m{i}_0')
    common=now()-t
    functions.append([f])
    decision=timed(h,job)
    plans.append(dict(model=job[0],index=job[1],h=h,common=common,decision=decision))
    if decision[0]:search(i)
assert all(len(fs)==1+2*p['decision'][0] for p,fs in zip(plans,functions))
def seal(file,obj):
    b=json.dumps(obj).encode()
    Path(file).write_bytes(b)
    print('locked',file,hashlib.sha256(b).hexdigest(),flush=True)
seal('deployment.json',plans)
for i,(job,p) in enumerate(zip(jobs,plans)):
    if not p['decision'][0]:search(i)
    p['uniform']=[timed(h,job) for h in range(4)]
seal('plans.json',plans)
tests=[]
for name,r in [('building',8),('home',32)]:
    im=np.load(name+'.npy')
    tests.append([sample(fs,example(job,im,r),15) for job,fs in zip(jobs,functions)])
seal('timings.json',dict(test=tests,loadtime=loadtime,pilotcost=pilotcost,arm=arm,cc=cc))

# Actual 1B-position stress check on the first shuffled Haar kernel.
# Same batch data repeated, two images, four alternating chunks per image.
i=next(i for i,p in enumerate(plans) if p['model']!='av1')
p=plans[i]
data=[]
for name,r in [('home',32),('building',8)]:
    x,y,ref=example(jobs[i],np.load(name+'.npy'),r)
    for turn,count in enumerate([488281,488281,488281,488282]):
        for k in [turn%2,1-turn%2]:
            f=functions[i][p['winner'] if k else 0]
            a,b=x.ctypes.data,y.ctypes.data
            t=now()
            f(a,b,count)
            dt=now()-t
            assert np.array_equal(y,ref)
            data.append([k,count,dt])
seal('counted.json',dict(i=i,data=data))
