"""Extract public code slices at build time. Do not publish upstream files."""
from pathlib import Path
from subprocess import check_output
import re
def source(repo,rev,path):
    return check_output(['curl','--retry','3','-fsSL',f'https://raw.githubusercontent.com/{repo}/{rev}/{path}']).decode()
y=source('nasa-jpl/L4YAML','27a4f1d08a76bf78a8c3f0aec951b75f4deadbf5','L4YAML/Spec/CharPredicates.lean')
p=source('nasa-jpl/PropertyKindCalculus','33faacefc880eff467f43c23ab951c962714fb17','PropertyKindCalculus/Bounds.lean')
o=source('Open-MBEE/OpenSysML','3b1ed00a080f85b4a6a8a924997cfa1c4e602860','client/opensysml/value.go')
r=source('ArduPilot/ardupilot','c48f309951ac40de8e596585094d78eda64bd524','libraries/AP_Math/AP_Math.cpp')
indicator=y.split('def isIndicatorBool',1)[1].split('\n\n',1)[0]
def body(name):
    return p.split('def '+name+' ',1)[1].split(':=',1)[1].split('\n\n',1)[0].strip().replace('b.q.magnitude','bound').replace('x.magnitude','x')
import json,sys
b=source('AVSLab/basilisk','489b81445d42e27aec1fa369241d5425f85282d8','src/architecture/utilities/rigidBodyKinematics.c')
plans=json.loads(Path('plans.json').read_text()) if sys.argv[1]=='optimized' else {}
def expression(name,lang):
    a=plans.get(name,dict(mask=1023,shift=0,period=1024))
    x='x'
    if a['mask']!=1023:x=f"({x} {'&&&' if lang=='lean' else '&'} {a['mask']})"
    if a['shift']:x=f"({x} {'>>>' if lang=='lean' else '>>'} {a['shift']})"
    if a['period']<=a['mask']>>a['shift']:x+=f" % {a['period']}"
    if lang=='lean':return f'@[noinline] def fast_{name} (a : ByteArray) (x : Nat) : UInt8 := a[{x}]!'
    if lang=='cpp':return f'FN fast_{name}(const Bytes& a,unsigned x){{return a[{x}];}}'
    return f'func fast_{name}(a []byte,x int) byte{{return a[{x}]}}'
def emit(lang,file,names,**subs):
    s=Path(lang+'.in').read_text()
    for k,v in subs.items():s=s.replace(k,v)
    Path(file).write_text(s.replace('GENERATED','\n'.join(expression(n,lang) for n in names.split())))
def extract(src,sig):
    return sig+src.split(sig,1)[1].split('\n}',1)[0]+'\n}\n'
emit('lean','Main.lean','kernel yaml pkc',INDICATOR='def isIndicatorBool'+indicator,
     BOUNDS='def low (bound x : Nat) := '+body('LowerBound.leb')+'\ndef high (bound x : Nat) := '+body('UpperBound.geb'))
emit('go','runner.go','sysml',RATIONAL=o[o.index('type Rational struct'):o.index('// String spells the rational')])
emit('cpp','runner.cpp','robotics spacecraft coprime',SLICES=extract(r,'int wrap_360(const int angle)')+
    extract(r,'template <typename T>\nT wrap_180(const T angle)')+extract(b,'void Euler3212C(double* q, double C[3][3])'))
