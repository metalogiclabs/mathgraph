"""Pinned public libaom source. Materialize reference only on the qualification runner."""
import json,random,re,sys,hashlib
from pathlib import Path
from subprocess import check_output
REV='402e264b94fd74bdf66837da216b6251805b4ae4'
def fetch(path):
    return check_output(['curl','-fsSL','--retry','4',f'https://raw.githubusercontent.com/arthenica/libaom/{REV}/{path}']).decode()
src=fetch('av1/common/resize.c')
defs=fetch('aom_dsp/aom_filter.h')
assert '#define RS_SCALE_SUBPEL_BITS 14' in defs and '#define RS_SUBPEL_BITS 6' in defs
assert '#define SUBPEL_TAPS 8' in defs and '#define FILTER_BITS 7' in defs
prefix="""#pragma once
#include <stdint.h>
#define RS_SCALE_SUBPEL_BITS 14
#define RS_SCALE_EXTRA_OFF 128
#define RS_SCALE_EXTRA_BITS 8
#define RS_SUBPEL_BITS 6
#define RS_SUBPEL_MASK 63
#define FILTER_BITS 7
#define SUBPEL_TAPS 8
#define AOMMAX(a,b) ((a)>(b)?(a):(b))
#define AOMMIN(a,b) ((a)<(b)?(a):(b))
#define ROUND_POWER_OF_TWO(a,b) (((a)+(1<<((b)-1)))>>(b))
static inline uint8_t clip_pixel(int v){return v<0?0:v>255?255:v;}
typedef int16_t InterpKernel[8];
#define filteredinterp_filters1000 nullptr
"""
def block(sig,ending):
    return sig+src.split(sig,1)[1].split(ending,1)[0]+ending+'\n'
banks={}
for band in (500,625,750,875):
    piece=block('static const InterpKernel filteredinterp_filters'+str(band),'\n};')
    prefix+=piece
    banks[band]=[list(map(int,re.findall(r'-?\d+',row))) for row in re.findall(r'\{([^{}]+)\}',piece)]
    assert len(banks[band])==64 and all(len(row)==8 and sum(row)==128 for row in banks[band])
for sig in ['static const InterpKernel *choose_interp_filter(', 'static void interpolate_core(', 'static void interpolate(']:
    prefix+=block(sig,'\n}')
Path('reference.h').write_text(prefix)
def graph(n,m):
    ratio=m*16
    bank=banks[875 if ratio>=13*n else 750 if ratio>=11*n else 625 if ratio>=9*n else 500]
    dy=((n<<14)+m//2)//m
    y=(((n-m)<<13)+m//2)//m+128
    rows=[]
    for x in range(m):
        rows.append([[max(0,min(n-1,(y>>14)-3+k)),c] for k,c in enumerate(bank[(y>>8)&63])])
        y+=dy
    return [n,rows]
pool=[(n,m) for n in range(8,37) for m in range((n+1)//2+1,n)]
seed=sys.argv[1]
jobs=random.Random(seed).sample(pool,100)
graphs=[graph(n,m) for n,m in jobs]
assert len(set(map(str,graphs)))==100
Path('graphs.json').write_text(json.dumps(graphs))
Path('seed').write_text(seed)
Path('instances.h').write_text('Job jobs[]={\n'+''.join(
    f'{{{n},{m},batch<{n},{m},0,{i}>,batch<{n},{m},1,{i}>,batch<{n},{m},2,{i}>}},\n' for i,(n,m) in enumerate(jobs))+'};\n')
Path('calls.h').write_text(''.join(f'if constexpr(I=={i}){{if constexpr(K==1) direct_{i}(x,y);else v3_{i}(x,y);}}\n' for i in range(100)))
print('seed',seed,'pool',len(pool),'outputs',sum(m for n,m in jobs),'source',hashlib.sha256(src.encode()).hexdigest())
