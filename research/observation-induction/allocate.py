"""Fixed 5,000 paired calls per strategy: 1,000 pilot + 40 x 100."""
import json,sys,hashlib,secrets,random,subprocess,math
from pathlib import Path
from functools import lru_cache

def launch(*cmd):
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
pool=[launch('lean','--run','Native.lean'),launch('./rational'),launch('./heading')]
def ask(d,x,y,u,v):
    if d==4:return int((math.gcd(x,u)==1)!=(math.gcd(y,u)==1))
    p=pool[max(0,d-1)]
    line=f'{d} {x} {y} {u} {v}' if d<2 else f'{x} {y}'
    print(line,file=p.stdin,flush=True)
    return int(p.stdout.readline())
used=[set() for _ in range(5)]
def item(d,r):
    while True:
        u=v=0
        if d==0:x,y=sorted(r.sample(range(32,111),2))
        if d==1:
            u=r.randrange(100,100000)
            v=u+r.randint(2,20)
            x=u-r.randint(1,20)
            y=x+r.randint(1,8)
        if d==2:
            x=2**r.randint(54,59)+r.randrange(1000000)
            y=x+r.randint(1,8)
        if d==3:
            x=r.randrange(360)
            y=x+r.randint(1,20)
        if d==4:
            u=r.randrange(2,1000)
            x=r.randrange(100000)
            y=x+r.randint(1,20)
        key=x,y,u,v
        if key not in used[d]:
            used[d].add(key)
            return key
def queues(r):
    return [[item(d,r) for _ in range(40)] for d in range(5)]
def execute(q,limits):
    traces=[]
    for d,limit in enumerate(limits):
        calls=[]
        index=t=0
        for _ in range(limit):
            x,y,u,v=q[d][index]
            out=ask(d,x+t,y+t,u,v)
            calls.append([index,t,out])
            if out or t==15:
                index+=1
                t=0
            else:t+=1
        traces.append(calls)
    return traces
def completed(trace,b):
    return sum(int(hit or t==15) for _,t,hit in trace[:b])
def save(f,x):
    data=json.dumps(x,separators=(',',':'))
    Path(f).write_text(data)
    return hashlib.sha256(data.encode()).hexdigest()

def allocate(curves):
    stages=[[0]*11]
    prev=[[] for _ in range(11)]
    for curve in curves:
        level=[]
        for b in range(11):
            level.append(max((stages[-1][b-k]+curve[k],prev[b-k]+[k]) for k in range(min(b,6)+1)))
        stages.append([v for v,_ in level])
        prev=[a for _,a in level]
    return prev[10],stages

def proof(curves,choice,stages):
    out=['import Portfolio','open Portfolio','set_option maxHeartbeats 5000000']
    for name,vec in [('f'+str(i),v) for i,v in enumerate(curves)]+[('p'+str(i),v) for i,v in enumerate(stages[1:])]:
        typ='K' if len(vec)==7 else 'B'
        out.append(f'def {name} (i : {typ}) : Nat := ({vec} : List Nat)[i.val]!')
    for i in range(5):
        prev='(fun _ => 0)' if i==0 else 'p'+str(i-1)
        out.append(f'theorem l{i} : Layer f{i} {prev} p{i} := by decide +kernel')
    picked=' '.join(map(str,choice))
    out.extend([f'example : Feasible {picked} := by unfold Feasible; decide +kernel',
      f'theorem attained : score f0 f1 f2 f3 f4 {picked} = p4 10 := by decide +kernel',
      f'theorem winner (a b c d e : K) (ok : Feasible a b c d e) : score f0 f1 f2 f3 f4 a b c d e ≤ score f0 f1 f2 f3 f4 {picked} := by',
      '  rw [attained]','  exact upper _ _ _ _ _ _ _ _ _ _ l0 l1 l2 l3 l4 a b c d e ok','#print axioms winner'])
    Path('Winner.lean').write_text('\n'.join(out)+'\n')
pilotseed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
r=random.Random(pilotseed)
pilot=[]
for _ in range(5):
    q=queues(r)
    pilot.append([q,execute(q,[40]*5)])
curves=[[sum(completed(t[d],10+5*k) for _,t in pilot) for k in range(7)] for d in range(5)]
choice,stages=allocate(curves)
caps=[10+5*k for k in choice]
assert sum(caps)==100
density=[10]*5
for d in sorted(range(5),key=lambda i:-curves[i][-1]):
    density[d]+=min(30,100-sum(density))
proof(curves,choice,stages)
lock=save('pilot.json',[pilot,curves,caps,density])
print('pilot',curves,flush=True)
print('budget',caps,density,lock,flush=True)
draw=sys.argv[2] if len(sys.argv)>2 else secrets.token_hex(16)
print('seed',pilotseed,draw,flush=True)
r=random.Random(draw)
qs=[queues(r) for _ in range(40)]
live=[execute(q,caps) for q in qs]
print('lock',save('live.json',live),flush=True)
# All comparison and counterfactual calls are made AFTER the live portfolio.
uniform=[execute(q,[20]*5) for q in qs]
greedy=[execute(q,density) for q in qs]
full=[execute(q,[40]*5) for q in qs]
save('counter.json',[qs,uniform,greedy,full])
for p in pool:
    p.stdin.close()
    assert p.wait()==0
