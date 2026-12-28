"""A frozen membership learner gets no state tokens. Score before disclosing graphs."""
import native as N
import hashlib,sys,json,subprocess,tempfile,shutil,random,collections,itertools
from pathlib import Path
from collections import Counter,defaultdict
R=random.Random(N.seed^112937)
def follow(t,w,x=0):
    for a in w:x=t[x][int(a)+1]
    return x
def pred(t,w,x=0):return t[follow(t,w,x)][0]
def blind(proc,start,step,read):
    def send(v):print(json.dumps(v),file=proc.stdin,flush=True)
    def state(w):
        x=start
        for a in w:x=step(x,int(a))
        return x
    def val(x):return sum(v<<i for i,v in enumerate(read(x)))
    seen={};send('learn')
    while True:
        op,w=json.loads(proc.stdout.readline())
        if op=='done':break
        assert op=='read' and w not in seen
        seen[w]=val(state(w));send(seen[w])
    info=w
    for i,(x,y,s,a,b) in enumerate(info['fail']):
        assert all(seen[x+r]==seen[y+r] for r in info['features'][:i+1])
        assert a!=b and a==seen[x+s] and b==seen[y+s]
    # Commit a full prediction machine before selecting the secret challenge.
    digest=hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()
    guesses=[]
    for length in (4,5,6,9,17,41,97,251):
        batch=set()
        for _ in range(300):
            w=''.join(R.choices('012',k=length))
            if w not in seen:batch.add(w)
            if len(batch)==32:break
        for w in sorted(batch):guesses.append([w,pred(info['base'],w),pred(info['model'],w)])
    assert len(guesses)>=128
    lock=dict(hash=digest,query=seen,learner=info,guesses=guesses)
    print(json.dumps(lock,separators=(',',':')),file=commits,flush=True)
    # No training after the commitment. All held-out words now go to the adapter.
    answers=[val(state(w)) for w,_,_ in guesses]
    return lock,answers

def graph(start,step,read):
    states=[start];ids={start:0};rows=[]
    for x in states:
        row=[int(''.join(str(int(z)) for z in reversed(read(x))),2)]
        for j in range(3):
            y=step(x,j)
            if y not in ids:ids[y]=len(states);states.append(y)
            row.append(ids[y])
        rows.append(row)
    return rows

def rival(G,M):
    # Exhaustive product. Find a shortest counterexample or certify equivalence.
    q=[(0,0)];paths={q[0]:''}
    for x,y in q:
        if G[x][0]!=M[y][0]:return paths[x,y]
        for a in range(3):
            pair=G[x][a+1],M[y][a+1]
            if pair not in paths:paths[pair]=paths[x,y]+str(a);q.append(pair)
    return None

def certify(proc,G,ix):
    print(json.dumps(['close',G]),file=proc.stdin,flush=True)
    C,Q,sizes,witness=json.loads(proc.stdout.readline())
    assert len(C)==len(G) and set(C)==set(range(len(Q))) and C[0]==0
    assert len(witness)+1==len(sizes)
    for i,(v,*edges) in enumerate(G):
        assert Q[C[i]]==[v]+[C[t] for t in edges]
    assert rival(G,Q)==None
    def flat(x):return ' '.join(map(str,itertools.chain.from_iterable(x)))
    for t in (flat(G),flat(Q),' '.join(map(str,C))):print(t,file=cert)
    if len(G)<=10:
        args=' '.join('#['+s.replace(' ',',')+']' for s in (flat(G),flat(Q),' '.join(map(str,C))))
        print(f'theorem checked{ix} : Representation.valid {args} = true := by decide +kernel',file=examples)
    return C,Q,sizes,witness

def main():
    print('LEARNER',hashlib.sha256(Path('invent.py').read_bytes()).hexdigest(),flush=True)
    totals=defaultdict(Counter)
    # Copy each domain instance before advancing its generator.
    # No verification feedback reaches any membership learner.
    with tempfile.TemporaryDirectory() as d:
        shutil.copy('invent.py',d)
        def child():return subprocess.Popen([sys.executable,'-I','invent.py'],cwd=d,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        learner=child();checker=child()
        for ix,(label,start,step,read) in enumerate(N.cases()):
            lock,truth=blind(learner,start,step,read)
            G=graph(start,step,read)
            I=lock['learner'];M=I['model'];B=I['base']
            assert all(pred(G,w)==v for w,v in lock['query'].items())
            C,Q,sizes,witness=certify(checker,G,ix)
            base_failure=rival(G,B);failure=rival(G,M)
            spent={follow(G,w) for w in lock['query']}
            tally=Counter(cases=1,reads=len(lock['query']),invented=int(bool(I['fail'])),features=len(I['fail']),raw=len(G),classes=len(Q),base_exact=int(base_failure==None),exact=int(failure==None),repaired=int(failure!=None),constant=int(len(Q)==1))
            for (w,b,m),y in zip(lock['guesses'],truth,strict=True):
                assert w not in lock['query'] and pred(G,w)==y==pred(Q,w)
                fresh=follow(G,w) not in spent
                tally.update(n=1,baseline=int(b==y),right=int(m==y),fresh=int(fresh),fright=int(fresh and m==y),fbase=int(fresh and b==y),wins=int(m==y!=b),losses=int(b==y!=m))
            totals[label].update(tally)
            print(json.dumps(dict(label=label,truth=truth,old=base_failure,failure=failure,sizes=sizes,witness=witness,metrics=tally)),file=scores)
        for p in [learner,checker]:p.stdin.close();assert p.wait()==0
    assert ix==107
    for d,t in list(totals.items())+[('all',sum(totals.values(),Counter()))]:
        print('RESULT',d,dict(t))
if __name__=='__main__':
    with open('cert.txt','w') as cert,open('Examples.lean','w') as examples,open('guesses.jsonl','w') as commits,open('scores.jsonl','w') as scores:
        examples.write(Path('Representation.lean').read_text().split('def parseRow')[0])
        main()
