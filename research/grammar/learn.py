"""Input alphabet cardinality and opaque equality classes only."""
from itertools import product
from os.path import commonprefix

def words(n,d):
    for k in range(d+1):
        for t in product('0123456789'[:n],repeat=k):yield ''.join(t)

def transition(table,word):
    q=0
    out=table['initial']
    for c in word:
        edge=table['rules'][q]['next'].get(c)
        if edge is None:return None
        v,q=edge
        out+=v
    return out+table['rules'][q]['end']

def compile_map(examples,n,d):
    # Onward outputs. Infer recursive productions by continuation signatures.
    pp={x:y for x,y in examples.items()}
    kids={w:{} for w in pp}
    for w in sorted(pp,key=len,reverse=True):
        if w:
            if w[:-1] not in pp:return None
            kids[w[:-1]][w[-1]]=w
            pp[w[:-1]]=commonprefix([pp[w[:-1]],pp[w]])
    end={w:y[len(pp[w]):] for w,y in examples.items()}
    for radius in range(1,d):
        signature={w:(end[w],) for w in examples}
        for _ in range(radius):
            signature={w:(end[w],tuple(sorted((c,pp[v][len(pp[w]):],signature[v])
                for c,v in kids[w].items()))) for w in examples}
        index={}
        agenda=['']
        index[signature['']]=0
        rules=[]
        for w in agenda:
            if len(w)+radius>=d:break
            arcs={}
            for c,v in sorted(kids[w].items()):
                key=signature[v]
                if key not in index:
                    index[key]=len(index)
                    agenda.append(v)
                arcs[c]=[pp[v][len(pp[w]):],index[key]]
            rules.append({'end':end[w],'next':arcs})
        if len(agenda)!=len(rules):continue
        table={'initial':pp[''],'rules':rules}
        if all(transition(table,w)==examples.get(w) for w in words(n,d)):
            return table
    return None

def learn(n,ids,d=5):
    if not 1<=n<=6:raise ValueError('alphabet budget')
    data=dict(zip(words(n,d+1),ids,strict=True))
    rep={}
    for w,y in data.items():rep.setdefault(y,w)
    canonical={w for w in rep.values() if len(w)<=d}
    # A quotient must be stable when a further input is appended.
    for w,y in data.items():
        if len(w)<=d and any(data[w+c]!=data[rep[y]+c] for c in '0123456789'[:n]):
            return None
    candidates=[]
    for direction in (1,-1):
        grammar=compile_map({w[::direction]:'' for w in canonical},n,d)
        if not grammar:continue
        updates=[compile_map({w[::direction]:rep[data[w+c]][::direction]
                              for w in canonical},n,d) for c in '0123456789'[:n]]
        if all(updates):
            candidates.append(dict(direction=direction,grammar=grammar,updates=updates))
    return min(candidates,key=lambda m:sum(len(t['rules']) for t in m['updates']),default=None)
