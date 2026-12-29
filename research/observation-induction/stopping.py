"""Empirical optimal stopping on paid, progressively larger menus."""
import sys,json,hashlib,collections
from pathlib import Path
from stages import stages

def key(j):
    return '%d/%d/%d'%(len(j['price']),sum(j['uses']>=u for u in (4,25,500)),len(j['rows'])>15)

def learn(data):
    ledger={}
    proofs=['import Stop','open Inquiry','set_option maxHeartbeats 4000000']
    def visit(h,arr,d):
        now=sum(r[d][0] for r in arr)
        if not arr or d==len(arr[0])-1:
            return now,f'(.leaf {now})','.stop'
        # Include one unit to dispatch the next decision per reached task.
        fee=sum(r[d+1][1]-r[d][1]+1 for r in arr)
        parts=[[],[]]
        for r in arr:
            parts[int(r[d+1][0]<r[d][0])].append(r)
        a,ta,pa=visit(h+'0',parts[0],d+1)
        b,tb,pb=visit(h+'1',parts[1],d+1)
        buy=fee+a+b<now
        ledger[h]=[buy,len(arr),now-a-b,fee]
        return min(now,fee+a+b),f'(.step {now} {fee} {ta} {tb})',f'(.buy {pa} {pb})' if buy else '.stop'
    for i,(k,rows) in enumerate(sorted(data.items())):
        v,t,p=visit(k+':',rows,0)
        proofs.extend([f'def t{i} : Tree := {t}',f'def p{i} : Policy := {p}',
          f'theorem fit{i} : ∀ q, cost t{i} p{i} ≤ cost t{i} q := verified _ _ (by decide +kernel)',
          f'example : cost t{i} p{i} = {v} := by decide +kernel'])
    Path('Fit.lean').write_text('\n'.join(proofs)+'\n')
    return ledger

def run(j,ledger):
    # Lazy generator. The next size is evaluated only on a buy decision.
    it=stages(j)
    h=key(j)+':'
    incumbent,work=next(it)
    route=[[incumbent,work]]
    while ledger.get(h,[False])[0]:
        value,work=next(it)
        h+=str(int(value<incumbent))
        incumbent=value
        route.append([incumbent,work])
    return route

if __name__=='__main__':
    if sys.argv[1]=='train':
        bins=collections.defaultdict(list)
        for j in json.load(sys.stdin):
            bins[key(j)].append(list(stages(j)))
        policy=learn(bins)
        Path('policy.json').write_text(json.dumps(policy,sort_keys=True))
        print('lock',hashlib.sha256(Path('policy.json').read_bytes()).hexdigest(),len(policy),'nodes',len(bins),'roots')
        print('training',sum(r[-1][1] for group in bins.values() for r in group))
    else:
        policy=json.loads(Path('policy.json').read_text())
        json.dump([run(j,policy) for j in json.load(sys.stdin)],sys.stdout)
