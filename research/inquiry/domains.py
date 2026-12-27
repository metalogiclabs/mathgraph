"""Adapters expose executable semantics, never a hidden deployment label."""
import subprocess,os
from functools import lru_cache

@lru_cache(None)
def filters(tokens,w):
    # One native invocation per configuration. Batch stdin is the complete
    # binary corpus through length five. Prevent a blank pattern matching all.
    corpus=''.join(bin(i)[3:]+'\n' for i in range(2,64))
    pat='|'.join(t for j,t in enumerate(tokens) if w>>j&1) or '^$'
    p=subprocess.run(['grep','-E','--',pat],input=corpus,text=True,
        capture_output=True,env=dict(os.environ,LC_ALL='C'))
    assert p.returncode in (0,1)
    return set(p.stdout.splitlines())

def adapter(d):
    if d['domain']=='math':
        def value(w,x):
            z=0
            for j in range(5):
                z=z*x+d['offset'][j]+(1 if w>>j&1 else -1)
            return z%d['prime']%2
        return lambda w,p:value(w,int('1'+p,2)),lambda w:value(w,d['target'])
    if d['domain']=='software':
        def match(w,p):return int(p in filters(tuple(d['tokens']),w))
        return match,lambda w:match(w,d['target'])
    # Contact-free route simulation on a monotone grid. Read whether the
    # entire proposed route is clear. Decide existence of any clear route.
    end=d['end']
    def free(w,x,y):
        if not (0<=x<=end and 0<=y<=end):return False
        return not any(w>>j&1 and a==x and b==y for j,(a,b) in enumerate(d['cells']))
    def read(w,p):
        x=y=0
        for t in p:
            x+=int(t=='0');y+=int(t=='1')
            if not free(w,x,y):return 0
        return 1
    def decide(w):
        S={(0,0)}
        for _ in range(2*end):
            S={(x,y) for a,b in S for x,y in ((a+1,b),(a,b+1)) if free(w,x,y)}
        return int(bool(S))
    return read,decide
