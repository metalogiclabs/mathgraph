import json,subprocess,random,tempfile,sys,shutil,itertools
from pathlib import Path
from tasks import tasks,reference,node

def cold(model,ws):
    with tempfile.TemporaryDirectory() as root:
        shutil.copy('vm.py',root)
        script="""import sys,json
sys.path.insert(0,'.')
from vm import execute
m,ws=json.load(sys.stdin)
print(json.dumps([execute(m,w) for w in ws]))"""
        return json.loads(subprocess.check_output([sys.executable,'-I','-c',script],cwd=root,input=json.dumps([model,ws]),text=True))
if __name__=='__main__':
    for name,A in tasks.items():
        model=json.load(open(name+'.json'))
        if model is None:
            print(name,'UNKNOWN')
            continue
        syms='012345'[:len(A)]
        rng=random.Random(20261222)
        ws=[''.join(rng.choices(syms,k=n)) for n in [7,13,31,64,128] for _ in range(1000)]
        ws+=[''.join(p)*32 for p in itertools.product(syms,repeat=3)]
        results=cold(model,ws)
        assert len(results)==len(ws)
        oracle=node(name,ws+results)
        for i,(w,r) in enumerate(zip(ws,results)):
            assert reference(name,w)==reference(name,r)==oracle[i]==oracle[i+len(ws)],(name,w,r)
        assert cold(model,results)==results
        print(name,'fresh',len(ws),'shortened',sum(len(r)<len(w) for w,r in zip(ws,results)))
