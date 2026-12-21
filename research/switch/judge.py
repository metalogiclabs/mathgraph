from audit import *
import subprocess
data=json.load(open('predictions.json'))
gs=json.load(open('graphs.json'))
for line in Path('pins').read_text().splitlines():
    h,file=line.split()
    p=Path(file)
    if p.stem not in data:continue
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
    g=gs[p.stem]
    pairs=[]
    for r,u,v,b in cases(g,data[p.stem]):
        if v==u[::-1]:
            name,s=instance(g,r,u,v)
            pairs.append((name+' '+s,b))
        else:assert not b
    run=subprocess.run(['java','-Xmx256m',str(Path(__file__).with_name('Judge.java')),file],
        input=''.join(a+'\n' for a,b in pairs),capture_output=True,text=True)
    if run.returncode:
        print(file,run.stderr[:350],flush=True)
        continue
    got=run.stdout.splitlines()
    assert got==[str(int(b)) for a,b in pairs]
    print(file,len(got),'Java matches',flush=True)
