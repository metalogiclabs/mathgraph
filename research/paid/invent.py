"""Membership queries only. Standard observation-table refinement with new
suffix features synthesized from a failing continuation."""
import sys,json,itertools
A="012"
def learn(query):
    cache={}
    def read(w):
        if w not in cache:cache[w]=query(w)
        return cache[w]
    tests=[''.join(w) for n in range(4) for w in itertools.product(A,repeat=n)]
    for w in tests:read(w)
    features=[''];fail=[];initial=None
    while True:
        def feature(w):return tuple(read(w+s) for s in features)
        reps=[''];index={feature(''):0};model=[]
        # Close the table, using fresh membership queries as needed.
        for r in reps:
            row=[read(r)]
            for a in A:
                v=feature(r+a)
                if v not in index:index[v]=len(reps);reps.append(r+a)
                row.append(index[v])
            model.append(row)
        if initial is None:initial=model
        for w in list(cache):
            i=0;path=[0]
            for a in w:i=model[i][1+int(a)];path.append(i)
            if model[i][0]==cache[w]:continue
            # Telescope from the observed word to its failed prediction.
            for j,a in enumerate(w):
                x=reps[path[j]]+a;y=reps[path[j+1]];s=w[j+1:]
                if read(x+s)!=read(y+s):
                    assert s not in features and feature(x)==feature(y)
                    fail.append([x,y,s,read(x+s),read(y+s)])
                    features.append(s);break
            else:raise AssertionError()
            break
        else:return dict(base=initial,model=model,features=features,fail=fail,reps=reps)
        # Length-three seed only. Stop adding speculative features once the
        # seed is consistent and further table growth exceeds the fixed cap.
        if len(features)>=8 or len(cache)>1200:
            features.pop();fail.pop()
            return dict(base=initial,model=model,features=features,fail=fail,reps=reps)
def close(G):
    # After predictions are locked, refine current output into a stable code.
    def number(rows):
        seen={}
        return [seen.setdefault(v,len(seen)) for v in rows]
    C=number(r[0] for r in G);sizes=[max(C)+1];proof=[]
    while True:
        D=number((C[i],C[a],C[b],C[c]) for i,(_,a,b,c) in enumerate(G))
        if D==C:break
        first={}
        for i,v in enumerate(C):
            j=first.setdefault(v,i)
            if D[j]!=D[i]:
                a=next(a for a in range(1,4) if C[G[i][a]]!=C[G[j][a]])
                proof.append([i,j,a-1]);break
        C=D;sizes.append(max(C)+1)
    Q=[None]*sizes[-1]
    for i,(v,a,b,c) in enumerate(G):Q[C[i]]=[v,C[a],C[b],C[c]]
    return C,Q,sizes,proof
if __name__=='__main__':
    def ask(w):
        print(json.dumps(['read',w]),flush=True)
        return int(input())
    for l in sys.stdin:
        req=json.loads(l)
        if req=='learn':print(json.dumps(['done',learn(ask)]),flush=True)
        elif req[0]=='close':print(json.dumps(close(req[1])),flush=True)
