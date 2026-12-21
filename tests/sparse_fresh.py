import hashlib,itertools,json,os,secrets,subprocess
from pathlib import Path
import pandas as mi

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

def session(cmd,oracle):
    d={'alphabet':'abc','observations':{}}
    for _ in range(200):
        r=json.loads(subprocess.check_output(cmd,input=json.dumps(d).encode()))
        assert r['authority']=='advisory'
        if r['status']=='CANDIDATE':
            assert r['queries']==len(d['observations'])
            return r,d
        x=r['input']
        assert x not in d['observations']
        d['observations'][x]=oracle(x)
    raise AssertionError

def emit(m,q,w):
    out=''
    for a in w:
        q,s=m['states'][q]['step'][a]
        out+=s
    return out

def words(n):
    return [''.join(w) for k in range(n+1) for w in itertools.product('abc',repeat=k)]

if __name__=='__main__':
    print(mi.__version__,flush=True)
    names=['duplicated','unique']
    secrets.SystemRandom().shuffle(names)
    for name in names:
        nonce=secrets.token_hex()
        print('commit',digest([name,nonce]),flush=True)
        def oracle(x):
            series=mi.Series(list(x),dtype='object')
            if name=='duplicated':
                return ''.join(str(int(b)) for b in series.duplicated())
            return ''.join(series.unique())
        a=session(['mathgraph-sparse'],oracle)
        b=session(['sh','plugins/devin/scripts/sparse.sh'],oracle)
        assert a==b
        r,d=a
        m=r['model']
        # Check every proposed suffix directly from the actual prefixes.
        signatures=[]
        for s in m['states']:
            p=s['prefix']
            outputs=[]
            for z in r['experiments']:
                assert p+z in d['observations'] or len(p+z)<=6
                tail=emit(m,m['states'].index(s),z)
                assert oracle(p+z)==oracle(p)+tail
                outputs.append(tail)
            assert outputs not in signatures
            signatures.append(outputs)
        # Only length 7..10 counts as held out.
        assert max(map(len,d['observations']))<7
        pool=[x for x in words(10) if len(x)>=7]
        pred=[m['initial']+emit(m,0,x) for x in pool]
        print('predicted',digest(pred),r['queries'],len(m['states']),r['experiments'],flush=True)
        truth=list(map(oracle,pool))
        print('reveal',name,nonce,len(pool),sum(x==y for x,y in zip(pred,truth)),flush=True)
        Path(name+'.json').write_text(json.dumps([r,d],indent=2))
        assert pred==truth
