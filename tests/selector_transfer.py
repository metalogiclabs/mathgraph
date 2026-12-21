"""Standalone black-box trial. Run from the checkout with installed MathGraph."""
import itertools, json, os, pathlib, random, subprocess, sys, tempfile, unicodedata
from pathlib import Path
from functools import lru_cache
V=["a","b","A"," a","a ","a  ","A ","a b","a  b","ab","AB","a\tb","ba","B","B ",""]
pairs=list(itertools.combinations(range(len(V)),2))
ops={'casefold':str.lower,'strip':str.strip,'lstrip':str.lstrip,'rstrip':str.rstrip,
     'remove_spaces':lambda x:x.replace(" ","").replace("\t",""),
     'collapse':lambda x:" ".join(x.split()),'sorted':lambda x:"".join(sorted(x)),
     'NFC':str,'NFKC':str}
def signature(expr):
    x=V
    for name in reversed(expr.replace(')','').split('(')[:-1]):
        x=list(map(ops[name],x))
    return tuple(x[a]==x[b] for a,b in pairs)
# Independent enumeration of all expressions, with no intermediate pruning.
universe={signature(a+'('+b+'(x))') for a in ops for b in ops}
def call(cmd,data,code=0):
    r=subprocess.run(cmd,input=json.dumps(data),text=True,capture_output=True,check=False)
    if r.returncode!=code:raise RuntimeError((cmd,r.returncode,r.stderr,r.stdout))
    return json.loads(r.stdout)
def trial(cmd,answer):
    rows=[[0,1,answer(0,1)]]
    left=universe.copy()
    while True:
        left={p for p in left if all(p[pairs.index((a,b))]==v for a,b,v in rows)}
        r=call(cmd,dict(values=V,observations=rows))
        assert r['authority']=='advisory'
        pred=list(map(signature,r['rules']))
        assert len(pred)==len(left) and set(pred)==left
        if len(left)==1:
            assert r['status']=='CANDIDATE'
            break
        def rank(j):
            a,b=pairs[j]
            yes=sum(p[j] for p in left)
            return (-yes*(len(left)-yes),len(V[a])+len(V[b]),j)
        j=min(range(len(pairs)),key=rank)
        assert r['status']=='QUERY' and tuple(r['pair'])==pairs[j]
        assert r['votes']==[p[j] for p in pred]
        a,b=pairs[j]
        rows.append([a,b,answer(a,b)])
    hold=[(i,a,b) for i,(a,b) in enumerate(pairs) if [a,b] not in [x[:2] for x in rows]]
    wrong=[(a,b) for i,a,b in hold if pred[0][i]!=answer(a,b)]
    print(cmd[0],rows,r['rules'],len(hold),wrong,flush=True)
    assert not wrong
    return rows
def main():
    assert __debug__
    commands=[['mathgraph-next'],['sh','plugins/devin/scripts/next-experiment.sh']]
    for cmd in commands:
        for rows in ([[0,1,True],[0,1,False]],[[0,1,1]],[[0,999,True]]):
            assert call(cmd,dict(values=V,observations=rows),2)['status']=='UNKNOWN'
    print('distinct behaviors',len(universe),flush=True)
    with tempfile.TemporaryDirectory() as root:
        files=[Path(root)/str(i) for i in range(len(V))]
        for p,s in zip(files,V):p.write_text(s+'\n')
        modes=['-q','-qi','-qZ','-qiw','-qiZ','-qw']
        random.SystemRandom().shuffle(modes)
        for flag in modes:
            @lru_cache(None)
            def answer(a,b):
                rc=subprocess.run(['diff',flag,files[a],files[b]],env=dict(os.environ,LC_ALL='C'),stdout=subprocess.DEVNULL).returncode
                if rc not in (0,1):raise RuntimeError(rc)
                return rc==0
            x=trial(commands[0],answer)
            answer.cache_clear()
            y=trial(commands[1],answer)
            assert x==y
            print('revealed',flag,flush=True)
if __name__=='__main__':main()
