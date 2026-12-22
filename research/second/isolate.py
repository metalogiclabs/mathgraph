from pathlib import Path
import tempfile,json,sys,shutil,subprocess

def cold(files,payload):
    with tempfile.TemporaryDirectory() as d:
        for f in files:shutil.copy(f,d)
        assert sorted(p.name for p in Path(d).iterdir())==sorted(files)
        script="import sys,runpy;sys.path.insert(0,'.');runpy.run_path("+repr(files[0])+",run_name='__main__')"
        return subprocess.check_output([sys.executable,'-I','-S','-B','-c',script],cwd=d,
            input=payload,text=True)
if __name__=='__main__':
    data=cold(['derive.py','vm.py','path.json','text.json'],Path('observations.json').read_text())
    rows={}
    for line in data.splitlines():
        name,alphabet,maps,info,child=json.loads(line)
        rows[name]=dict(alphabet=alphabet,maps=maps,info=info)
        print(name,rows[name])
        if child:Path(name+'Child.json').write_text(json.dumps(child,sort_keys=True))
    Path('results.json').write_text(json.dumps(rows,sort_keys=True))
