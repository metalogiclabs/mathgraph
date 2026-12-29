import sys,platform
sys.path.insert(0,'../compiler-v7')
from engine import Online
"""Paired measured lifetimes. No tuning or feedback to the compiler."""
from mgc7 import Compiler
from pathlib import Path
import sys,json,hashlib,subprocess,ctypes as C
import numpy as np
from time import perf_counter_ns as now
cc=sys.argv[1]
root=Path('obj')
root.mkdir(exist_ok=True)
start=now()
subprocess.run([cc,'-std=c++17','-march=native','-O3','-fPIC','-shared','../compiler-v7/host.cpp','-o','obj/host.so'],check=True)
drive=C.CDLL(str((root/'host.so').resolve())).drive
drive.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
drive.restype=None
host=now()-start
jobs=json.loads(Path('jobs.json').read_text())
events=json.loads(Path('events.json').read_text())
images=[np.load(str(i)+'.npy') for i in range(4)]
frames=[np.pad(x.astype(np.int64).cumsum(0).cumsum(1),((1,0),(1,0))).astype(np.int32) for x in images]

def oracle(raw,img):
    # Independent pixel summation via separated moving windows.
    out=np.zeros((32,16,256),np.int64)
    for j,row in enumerate(raw):
        for x,y,w,h,c in row:
            tile=img[y:y+31+h,x:x+255+w].astype(np.int64)
            a=np.lib.stride_tricks.sliding_window_view(tile,h,axis=0).sum(-1)
            b=np.lib.stride_tricks.sliding_window_view(a,w,axis=1).sum(-1)
            out[:,j,:]+=c*b
    return out


def rewrite(raw):
    result=[]
    for rects in raw:
        (x,y,w,h,c),*rest=rects
        if w>1: result.append([[x,y,1,h,c],[x+1,y,w-1,h,c],*rest])
        elif h>1:result.append([[x,y,w,1,c],[x,y+1,w,h-1,c],*rest])
        else: result.append(rects[::-1])
    return result

kinds=['generic','whole','rows','v8']
key=('arm' if platform.machine()=='aarch64' else 'x86')+('-clang' if cc=='clang++' else '-gcc')
t=now()
limit=json.loads(Path('policy.json').read_text())[key][-1]
load=now()-t
engines={}
init={}
for k in kinds:
    t=now()
    engines[k]=Online(cc,k,limit if k=='v8' else 0)
    init[k]=now()-t
out=np.empty((32,16,256),np.int32)
def execute(plan,index,batches):
    args=(*plan,frames[index].ctypes.data,out.ctypes.data,batches)
    start=now()
    drive(*args)
    return now()-start

logs=[]
references={}
def reference(i,j):
    if (i,j) not in references:references[i,j]=oracle(jobs[i][2],images[j])
    return references[i,j]
digest=hashlib.sha256()
for n,(i,image,alias) in enumerate(events):
    raw=jobs[i][2]
    if alias:raw=rewrite(raw)
    ref=reference(i,image)
    digest.update(ref.astype('<i4').tobytes())
    def pilot(plan):
        out.fill(-2147483648)
        ns=execute(plan,0,128)
        assert np.array_equal(out,reference(i,0))
        return ns
    timings={}
    for arm in kinds[n%4:]+kinds[:n%4]:
        t=now()
        plan,action=engines[arm].request(raw,pilot)
        prep=now()-t
        out.fill(-2147483648)
        ns=execute(plan,image,16384)
        assert np.array_equal(ref,out),(arm,i,image,alias)
        timings[arm]=[prep,ns,action]
    logs.append(timings)
for arm in kinds:assert len(engines[arm].entries)==16
record=dict(key=key,host=host,proof=int(Path('proof.ns').read_text()),load=load,init=init,logs=logs,digest=digest.hexdigest())
b=json.dumps(record).encode()
Path('trace.json').write_bytes(b)
print('sealed',key,len(events),hashlib.sha256(b).hexdigest(),digest.hexdigest())
