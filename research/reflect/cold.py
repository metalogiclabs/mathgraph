import tempfile,shutil,subprocess,sys,json
from pathlib import Path
from fractions import Fraction as Q
def invoke(p,entry,batch,refusal=False):
    with tempfile.TemporaryDirectory() as d:
        shutil.copy('vm.py',d)
        assert list(Path(d).iterdir())==[Path(d)/'vm.py']
        r=subprocess.run([sys.executable,'-I','-S','-B','vm.py'],cwd=d,input=json.dumps([p,entry,batch]),text=True,capture_output=True)
        if refusal:
            assert r.returncode and 'ValueError: undefined' in r.stderr
            return
        if r.returncode:raise RuntimeError(r.stderr)
        return json.loads(r.stdout)
def ask(p,xs):
    out=invoke(p,0,[[x] for x in xs])
    assert all(x[0]=='q' for x in out)
    return [Q(x[1]) for x in out]
def teach(p,x,y):return invoke(p,1,[[x,y]])[0]
