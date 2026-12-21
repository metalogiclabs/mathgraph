from itertools import product
from pathlib import Path
import subprocess,tempfile,json,os
def words(n):
    return [''.join(x) for k in range(n+1) for x in product(' a',repeat=k)]
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        reps={}
        result={}
        for i,x in enumerate(words(5)):
            f=Path(d)/str(i)
            f.write_text(x+'\n')
            for y,p in reps.items():
                code=subprocess.run(['diff','-qb',p,f],env=dict(os.environ,LC_ALL='C'),stdout=subprocess.DEVNULL).returncode
                if code not in (0,1):raise RuntimeError(code)
                if code==0:
                    result[x]=y
                    break
            else:
                reps[x]=f
                result[x]=x
        Path('source.json').write_text(json.dumps(result))
        print(len(result),len(reps))
