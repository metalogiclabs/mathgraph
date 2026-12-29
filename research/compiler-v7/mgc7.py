"""Online, append-only compiler. Native code never crosses a process boundary."""
from collections import Counter
from pathlib import Path
import ctypes as C
import subprocess,hashlib,platform
import numpy as np

def normalize(rects):
    a=Counter()
    for x,y,w,h,c in rects:
        assert all(type(z)==int for z in (x,y,w,h,c))
        assert 0<=x<x+w<=64 and 0<=y<y+h<=64 and abs(c)<32768
        for dx,dy,sign in [(0,0,1),(w,h,1),(w,0,-1),(0,h,-1)]:
            a[(y+dy)*321+x+dx]+=c*sign
    r=tuple(sorted((i,v) for i,v in a.items() if v))
    if sum(abs(c) for i,c in r)*320*128*255>=2**31:
        raise OverflowError('outside int32 contract')
    return r

def validate(raw,key):
    # Check every pixel coefficient, without enumerating input images.
    expected=np.zeros((65,65),dtype=np.int64)
    for x,y,w,h,c in raw:expected[y:y+h,x:x+w]+=c
    corner=np.zeros_like(expected)
    for i,c in key:corner[divmod(i,321)]=c
    assert np.array_equal(expected,corner.cumsum(0).cumsum(1))

def source(rows,block):
    code=[]
    for j,row in enumerate(rows):
        if j==0 or not block:
            code.append(f'extern "C" void r{j}(const int* __restrict x,int* __restrict y){{')
        target=j*256 if block else 0
        expr='+'.join(f'({c})*x[p+{i}]' for i,c in row) or '0'
        if block:
            if j==0:code.append('for(int p=0;p<256;p++){')
            code.append(f'y[p+{target}]={expr};')
        else:code.append(f'for(int p=0;p<256;p++)y[p]={expr};}}')
    if block:code+=['}}']
    return '\n'.join(code)

class Compiler:
    def __init__(self,cc,kind,root):
        self.cc=cc
        self.kind=kind
        self.root=root
        self.math=set()
        self.native={}
        self.libs=[]
        self.contract=(cc,platform.machine(),'i32-integral321-v1',256,16)
        self.serial=0
    def compile(self,rows,level):
        base=self.root/f'{self.kind}{self.serial}'
        self.serial+=1
        path=base.with_suffix('.cpp')
        path.write_text(source(rows,self.kind=='whole'))
        so=base.with_suffix('.so').resolve()
        subprocess.run([self.cc,'-std=c++17',f'-O{level}','-march=native','-shared','-fPIC',str(path),'-o',str(so)],check=True)
        lib=C.CDLL(str(so))
        self.libs.append(lib)
        return [C.cast(getattr(lib,f'r{i}'),C.c_void_p).value for i in range(1 if self.kind=='whole' else len(rows))]
    def request(self,raw,level):
        assert len(raw)==16 and level in (2,3)
        rows=tuple(map(normalize,raw))
        added=0
        if self.kind=='v7':
            for r,k in zip(raw,rows):
                if k not in self.math:
                    validate(r,k)
                    self.math.add(k)
                    added+=1
        if self.kind=='generic':
            data=[v for row in rows for v in [len(row),*(z for pair in row for z in pair)]]
            return (2,None,(C.c_int*len(data))(*data)),(0,0,0)
        context=(self.contract,level)
        if self.kind=='whole':keys=[(context,rows)]
        elif self.kind=='raw':keys=[(context,tuple(map(tuple,r))) for r in raw]
        else:keys=[(context,k) for k in rows]
        pending={k:row for k,row in zip(keys,rows) if k not in self.native}
        if pending:
            code=rows if self.kind=='whole' else list(pending.values())
            addresses=self.compile(code,level)
            self.native.update(zip(pending,addresses,strict=True))
        pointers=(C.c_void_p*len(keys))(*(self.native[k] for k in keys))
        return (int(self.kind!='whole'),pointers,None),(added,len(pending),int(bool(pending)))
