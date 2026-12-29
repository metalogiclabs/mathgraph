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
subprocess.run([cc,'-std=c++17','-march=native','-O3','-fPIC','-shared','host.cpp','-o','obj/host.so'],check=True)
drive=C.CDLL(str((root/'host.so').resolve())).drive
drive.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
drive.restype=None
host=now()-start
streams=json.loads(Path('streams.json').read_text())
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

kinds=['whole','raw','v7','generic']
engines={k:Compiler(cc,k,root) for k in kinds}
out=np.empty((32,16,256),np.int32)
events=[]
digest=hashlib.sha256()
for s,requests in enumerate(streams):
    for j,(name,offset,event,level,raw) in enumerate(requests):
        samples={}
        plans={}
        shift=(s+j)%4
        for k in kinds[shift:]+kinds[:shift]:
            t=now()
            plan,counts=engines[k].request(raw,level)
            ns=now()-t
            plans[k]=plan
            samples[k]=[counts,ns,[]]
        for r,img in enumerate(images):
            ref=oracle(raw,img)
            digest.update(ref.astype('<i4').tobytes())
            turn=(shift+r)%4
            for k in kinds[turn:]+kinds[:turn]:
                out.fill(-2147483648)
                args=(*plans[k],frames[r].ctypes.data,out.ctypes.data,1024)
                t=now()
                drive(*args)
                samples[k][2].append(now()-t)
                assert np.array_equal(ref,out),(s,j,r,k)
        events.append([s,event,samples])
result=dict(cc=cc,host=host,proof=int(Path('proof.ns').read_text()),events=events,digest=digest.hexdigest())
b=json.dumps(result).encode()
Path('trace.json').write_bytes(b)
print('sealed',len(events),hashlib.sha256(b).hexdigest(),digest.hexdigest(),flush=True)
