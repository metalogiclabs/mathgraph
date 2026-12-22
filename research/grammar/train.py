from tasks import tasks,labels
from learn import words,learn
import json,sys,subprocess,hashlib
from pathlib import Path
if __name__=='__main__' and len(sys.argv)>1:
    n,ids=json.load(sys.stdin)
    print(json.dumps(learn(n,ids),sort_keys=True))
elif __name__=='__main__':
    for name,alphabet in tasks.items():
        n=len(alphabet)
        ids=labels(name,words(n,6))
        # The learner receives only opaque integers.
        m=learn(n,ids)
        Path(name+'.json').write_text(json.dumps(m,sort_keys=True))
        print(name,len(ids),len(set(ids)),hashlib.sha256(json.dumps(ids).encode()).hexdigest(),bool(m))
