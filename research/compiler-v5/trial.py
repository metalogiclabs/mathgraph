"""Run primary deployment first. Fill in skipped counterfactuals only after sealing it."""
import sys,platform,json,hashlib,statistics
from pathlib import Path
from time import perf_counter_ns as now
sys.path.insert(0,'../compiler-v4')
# Reuse the original V4 oracle, native driver and timing protocol unchanged.
exec(Path('../compiler-v4/trial.py').read_text().split('plans=[]')[0])
from fit import bits
arm=platform.machine()=='aarch64'
hs=json.loads(Path('horizons.json').read_text())
t=now()
policy=json.loads(Path('policy.json').read_text())
loadtime=now()-t
def gate(h,job):
    j=policy['root']
    trace=[]
    while True:
        node=policy['nodes'][j]
        if len(node)==1:return [node[0],trace]
        i=node[0]
        v=(h//2 if i==0 else int(arm) if i==1 else int(cc=='clang++') if i==2
           else int(job[0]!='av1') if i==3 else h%2)
        trace.append([i,v])
        j=node[1+v]
def timed(h,job):
    start=now()
    action,path=gate(h,job)
    return [action,path,now()-start]

functions=[]
plans=[]
pilot=None
def search(i):
    global pilot
    job=jobs[i]
    fs=functions[i]
    t=now()
    if pilot is None:pilot=np.load('fruits.npy')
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
seal('timings.json',dict(test=tests,loadtime=loadtime,arm=arm,cc=cc))
