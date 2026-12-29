"""Shape-specialized direct code plus a costed search over schedules."""
import sys,ctypes,subprocess
from pathlib import Path
from collections import Counter
sys.path.insert(0,'../compiler-v3')
from mgc3 import clean,form
FEE=100_000_000
W=256

def budget(work):
    return min(range(3),key=[100*work,94*work+100*FEE,91*work+200*FEE].__getitem__)

def pick(k,pilot):
    return min(range(k+1),key=lambda i:pilot[i]*(103 if i else 100))

def emit(job,level):
    name,n,m,raw=job
    av=name=='av1'
    rows=[]
    if av:
        rows=[clean(row) for row in raw]
    else:
        for rects in raw:
            row=Counter()
            for x,y,w,h,c in rects:
                assert x+w<=64 and y+h<=64
                for dx,dy,sign in [(0,0,1),(w,h,1),(0,h,-1),(w,0,-1)]:
                    row[(y+dy)*321+x+dx]+=sign*c
            rows.append({i:v for i,v in row.items() if v})
    assert all(sum(abs(v) for v in r.values())*(255 if av else 320*128*255)<2**31-64 for r in rows)
    T='unsigned char' if av else 'int'
    c=['static inline unsigned char finish(int x){int v=(x+64)>>7;return v<0?0:v>255?255:v;}',
       'extern "C" void run(const '+T+'* __restrict x,'+T+'* __restrict y,int reps){',
       'while(reps--){']
    # The same assignments in contiguous groups, preserving layout and all stores.
    group=([m,m,(m+1)//2] if av else [m,4,1])[level]
    for start in range(0,m,group):
        c.append('for(int p=0;p<256;++p){')
        for j in range(start,min(start+group,m)):
            addr=(f'p*{n}' if av else 'p')
            expr=form(rows[j],{i:f'x[{addr}+{i}]' for i in rows[j]})
            c.append(f'y[p*{m}+{j}]=finish({expr});' if av else f'y[{j}*256+p]={expr};')
        c.append('}')
    c+=['asm volatile(""::"r"(y):"memory");','}}']
    return '\n'.join(c)

def build(job,level,compiler,base):
    path=Path(base+'.cpp')
    path.write_text(emit(job,level))
    flags=[]
    if job[0]=='av1' and level==1:
        flags=['-fno-tree-vectorize'] if compiler=='g++' else ['-fno-vectorize','-fno-slp-vectorize']
    lib=path.resolve().with_suffix('.so')
    subprocess.run([compiler,'-std=c++17','-O3','-march=native','-shared','-fPIC',*flags,str(path),'-o',str(lib)],check=True)
    fn=ctypes.CDLL(str(lib)).run
    fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int]
    fn.restype=None
    return fn
