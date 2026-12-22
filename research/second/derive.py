"""Search scaffold. Only the frozen donor supplies the state transitions."""
import itertools,json,sys
from pathlib import Path
from vm import execute

def classes(xs):
    ids={}
    return tuple(ids.setdefault(x,len(ids)) for x in xs)
def separates(labels,rows):
    return classes(zip(*rows))==labels
def derive(model,labels):
    n=next(i for i in range(1,10) if 1+i+i*i==len(labels))
    m=len(model['updates'])
    table={x:execute(model,x) for d in range(3) for x in map(''.join,itertools.product(map(str,range(m)),repeat=d))}
    accepted={}
    valid=0
    for f in itertools.product(map(str,range(m)),repeat=n):
        row=classes([table['']]+[table[x] for x in f]+[table[a+b] for a in f for b in f])
        if len(set(zip(labels,row)))==len(set(labels)):
            valid+=1
            accepted.setdefault(row,''.join(f))
    info=dict(tested=m**n,compatible=valid,partitions=len(accepted))
    rows=list(accepted)
    for k in range(1,len(rows)+1):
        witnesses=[idx for idx in itertools.combinations(rows,k) if separates(labels,idx)]
        if witnesses:
            info.update(width=k,minima=len(witnesses))
            maps=[accepted[x] for x in witnesses[0]]
            for i in range(k):
                assert not separates(labels,witnesses[0][:i]+witnesses[0][i+1:])
            return dict(grammar=model['grammar'],actions=[
                [model['updates'][int(f[j])] for f in maps] for j in range(n)],
                direction=model['direction'],start=['']*k),maps,info
    return None,[],info

if __name__=='__main__':
    rows=tuple(json.loads(sys.stdin.read()))
    for f in ['path','text']:
        m=json.loads(Path(f+'.json').read_text())
        alphabet=set(''.join([t['initial']+''.join(r['end']+''.join(x for x,q in r['next'].values()) for r in t['rules']) for t in m['updates']]))
        assert alphabet<=set('0123456789')
        child,maps,info=derive(m,rows)
        print(json.dumps([f,sorted(alphabet),maps,info,child]))
