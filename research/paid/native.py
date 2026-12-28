"""Fresh online trials. Always keep evaluator data separate from the chooser.
Cost after 39 steps is one additional action and one six-bit read.
No permission to infer equality from an observed tie.
"""
import random, json, itertools as it, math, os, re, subprocess, tempfile, hashlib, urllib.request, struct
from collections import Counter,defaultdict
from pathlib import Path
JS=r"""
// Input limited to observed response vectors and three labelled successor slots.
// Unseen successors are -1. Each candidate is a step and a terminal read.
function select(V,E) {
 const C=[]
 for(let x=0;x<V.length;x++) for(let j=0;j<3;j++)if(E[x][j]<0)C.push([x,j])
 const profiles=V[0].map((_,i)=>V.map(v=>v[i]).join(''))
 let weights=C.map(()=>0n),models=0,found=null
 for(let a of [125,-370,290])for(let b of [125,-370,290]){
   if(a===b)continue
   const ops=[a,b,45-a-b],S=[0]
   let valid=true
   for(let x=0;x<E.length;x++)for(let j=0;j<3;j++){
     const y=E[x][j];if(y<0)continue
     const z=S[x]+ops[j]
     if(S[y]!==undefined&&S[y]!==z)valid=false
     S[y]=z
   }
   if(!valid||new Set(S).size!==V.length)continue
   const support=new Map(profiles.map(t=>[t,[]]))
   for(let h=-18000;h<18000;h++){
     let t=''
     for(const z of S)t+=+(Math.abs((h+z+54000)%36000-18000)<=500)
     if(support.has(t))support.get(t).push([h,h===0?10000n:Math.abs(h)<=100?100n:1n])
   }
   if([...support.values()].some(p=>!p.length))continue
   models++;found=ops
   let total=1n,parts=[]
   for(const [t,H] of support){
     const n=profiles.filter(p=>p===t).length
     const m=H.reduce((r,v)=>r+v[1],0n)
     total*=m**BigInt(n)
     if(n>1)parts.push([H,m,BigInt(n*(n-1))])
   }
   C.forEach(([x,j],i)=>{
     for(const [H,m,p] of parts){
       let u=0n
       for(const [h,w] of H)if(Math.abs((h+S[x]+ops[j]+54000)%36000-18000)<=500)u+=w
       weights[i]+=total/(m*m)*p*u*(m-u)
     }
   })
 }
 // Exchangeable fallback when no structured model fits. Tied scores use FIFO.
 const best=weights.reduce((k,v,i)=>v>weights[k]?i:k,0)
 return {best,models,found,weights:weights.map(String),C}
}
const rl=require('readline').createInterface({input:process.stdin})
function* adaptive(b){
 const op=b.ops,wrap=x=>(x+54000)%36000-18000,states=[0],word=[''],seen=[b.rootbits],cache=new Map([[0,'']]),lines=[]
 for(const [u,i,v] of b.seen)if(i===states.length){let off=[...u].reduce((x,a)=>wrap(x+op[a]),0);cache.set(off,u);word.push(u);states.push(off);seen.push(v)}
 const H=Array.from({length:6},(_,i)=>Array.from({length:36000},(_,j)=>j-18000).filter(x=>states.every((s,j)=>+(Math.abs(wrap(x+s))<=500)===seen[j][i])))
 const mass=h=>h===0?10000:Math.abs(h)<=100?100:1
 function groups(){let g=new Map();H.forEach((_,i)=>{let tag=seen.map(v=>v[i]).join('');if(!g.has(tag))g.set(tag,[]);g.get(tag).push(i)});return [...g.values()].filter(x=>x.length>1)}
 for(let z=0;z<80;z++){
 let g=groups();if(!g.length)break
 let arr=g.map(I=>{let hs=H[I[0]],pre=[0];for(let h of hs)pre.push(pre.at(-1)+mass(h))
 let sum=x=>{let l=0,r=hs.length;while(l<r){let m=l+r>>1;if(hs[m]<=x)l=m+1;else r=m}return pre[l]}
 return {n:I.length,m:pre.at(-1),q:s=>sum(500-s)-sum(-501-s)+sum(36500-s)-sum(35499-s)+sum(-35500-s)-sum(-36501-s)}})
 let den=arr.reduce((d,x)=>d*BigInt(x.m)**2n,1n)
 let Q=[...cache.keys()],paths=new Map(Q.map(k=>[k,[k,'']]))
 let best=null
 for(let y of Q){
 let [start,s]=paths.get(y),cost=s.length+1
 if(!states.includes(y)){
 let u=0n
 for(let {n,m,q} of arr){let hit=q(y);u+=BigInt(n*(n-1))*BigInt(hit)*BigInt(m-hit)*(den/(BigInt(m)**2n))}
 if(u&&(!best||u*BigInt(best.cost)>best.u*BigInt(cost)))best={start,s,y,cost,u}
 }
 for(let i=0;i<3;i++){let t=wrap(y+op[i]);if(!paths.has(t)){paths.set(t,[start,s+i]);Q.push(t)}}
 }
 if(!best)break
 let {start,s,y,cost}=best,u=cache.get(start),a=start
 for(let j of s){u+=j;a=wrap(a+op[j]);cache.set(a,u)}
 let reply=yield [u,s,y,cost],gain=0
 for(let I of g){let k=I.filter(i=>reply[i]).length;gain+=k*(I.length-k)}
 seen.push(reply);states.push(y)
 for(let i=0;i<6;i++)H[i]=H[i].filter(h=>+(Math.abs(wrap(h+y))<=500)===reply[i])
 lines.push({u,s,y,cost,gain})
 }
 return null
}
let session
rl.on('line',s=>{
 let [op,x]=JSON.parse(s)
 if(op==='rank')console.log(JSON.stringify(select(...x)))
 else{
 if(op==='plan')session=adaptive(x)
 console.log(JSON.stringify(session.next(op==='plan'?undefined:x).value))
 }
})
"""
seed=int(os.getenv("DRAW",str(int.from_bytes(os.urandom(16),"big"))))
print("DRAW",seed,hashlib.sha256(JS.encode()).hexdigest(),flush=True)
R=random.Random(seed)
def perm(seq):return R.sample(list(seq),len(seq))
def cases():
    data=urllib.request.urlopen("https://raw.githubusercontent.com/dronekit/dronekit-la-testdata/master/log171.bin",timeout=60).read()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()=='e154767fed7c3fc7a3903becf35918c887364ed3'
    ang=[b-a for a,b in (struct.unpack_from('<HH',data,m.end()+12) for m in re.finditer(b'\xa3\x95\xa5',data))]
    assert len(ang)==2383
    for _ in range(36):
        h=R.sample(ang,6);op=perm([125,-370,290])
        yield 'heading',0,lambda x,a:(x+op[a])%36000,lambda x:[int(abs(math.remainder(y+x,36000))<=500) for y in h]
    for p in [17,19,23,29,31,37]*4:
        op=[(R.randrange(1,p),R.randrange(p)) for _ in range(3)]
        yield 'affine',tuple(R.sample(range(p),6)),lambda x,a:tuple((op[a][0]*v+op[a][1])%p for v in x),lambda x:[int(v in (0,1)) for v in x]
    for _ in range(18):
        start=perm([b'',b'\xff',bytes([R.randrange(194,224)]),bytes([R.randrange(224,240)]),bytes([R.randrange(240,245)]),b'\xe1\x80'])
        op=perm([R.randrange(128,144),R.randrange(144,160),R.randrange(160,192)])
        def ok(s):
            try:s.decode('utf8');return 1
            except UnicodeDecodeError:return 0
        yield 'UTF8',b'',lambda x,a:x+bytes([op[a]]) if len(x)<4 else x,lambda x:[ok(v+x) for v in start]
    Y=[(['','[','[[','[a','[a,','a: '],[']','a',',']),
       (['','{','{a','{a: ','{a: [','a: '],['}',']','a']),
       (['a: ','"','"a','a: "',"'",'a'],['"',"'",chr(92)]),
       (['a','a:','a: ','-','- ','a: b'],[': ','\n','b']),
       (['&x ','*x','[&x a, ','[','[a, ','---\n'],['*x','a',']']),
       (['%YAML ','%YAML 1.','%TAG ','%foo','%',''],['2','\n---\n','a'])]
    for rows,actions in Y:
        name='v'+str(R.randrange(10000));rows=[v.replace('a',name) for v in perm(rows)]
        ops=[v.replace('a',name) for v in perm(actions)]
        words=[w for l in range(6) for w in it.product(range(3),repeat=l)]
        lines=[r+''.join(ops[a] for a in w) for w in words for r in rows]
        inp=''.join(','.join(map(str,map(ord,x)))+'\n' for x in lines)
        raw=subprocess.check_output(['../../native/probe'],input=inp,text=True).splitlines()
        assert len(raw)==len(lines) and all(len(v.split())==3 and set(v.split())<={'true','false'} for v in raw)
        for k in range(3):
            bits={w:[int(v.split()[k]=='true') for v in raw[6*i:6*i+6]] for i,w in enumerate(words)}
            yield 'L4YAML',(),lambda x,a:x+(a,) if len(x)<5 else x,lambda x:bits[x]
    P=list(it.permutations(range(3)))
    src=['package P { private import ScalarValues::*; private import Collections::*; private import SequenceFunctions::*;']
    queries=[]
    for i in range(36):
        b=R.randrange(31,970);a=R.randrange(1,b)
        for j,v in enumerate([f'{a}/{b}',f'((1.0 ** 0.5)*{a}.0)/{b}.0',repr(a/b)]):src.append(f'attribute v{i}x{j} = {v};')
        for j,p in enumerate(P):
            src.append(f'attribute s{i}x{j} : Set {{ :>> elements = ('+','.join(f'v{i}x{a}' for a in p)+'); }')
            queries.append(f'P::s{i}x{j}.elements->size()')
    with tempfile.TemporaryDirectory() as d:
        f=Path(d,'fresh.sysml');f.write_text('\n'.join(src+['}']))
        out=subprocess.check_output(['../../native/sysml','-e','('+','.join(queries)+')',str(f)],text=True)
    counts=json.loads(re.findall(r'= (\[[^\]]+\])',out)[-1]);assert len(counts)==216
    for _ in range(12):
        rows=R.sample(list(it.product(range(36),P)),6);ops=perm([(0,1),(0,2),(1,2)])
        def step(x,a):
            i,j=ops[a];v=list(x);v[i],v[j]=v[j],v[i];return tuple(v)
        yield 'OpenSysML',P[0],step,lambda x:[int(counts[6*i+P.index(tuple(p[j] for j in x))]==1) for i,p in rows]

def verify(V,E,C):
    # Different algorithm. Partition possible phases at all threshold crossings
    # then count matching row assignments without sampling.
    from fractions import Fraction
    assert C==[[i,j] for i,row in enumerate(E) for j,y in enumerate(row) if y<0]
    hist=Counter(zip(*V));scores=[0]*len(C);models=0
    for ops in it.permutations([-370,125,290]):
        offsets={0:0}
        for x,j in it.product(range(len(V)),range(3)):
            if E[x][j]>=0:offsets.setdefault(E[x][j],offsets[x]+ops[j])
        if len(set(offsets.values()))!=len(V):continue
        if any(y>=0 and offsets[y]!=offsets[i]+ops[j] for i,row in enumerate(E) for j,y in enumerate(row)):continue
        probe=[offsets[i]+ops[j] for i,j in C]
        knots={-18000,-100,0,1,101,18000}
        for u in list(offsets.values())+probe:knots.update([-500-u,501-u])
        seg=defaultdict(list)
        for l,r in it.pairwise(sorted(knots)):
            weight=(r-l)*(10000 if l==0 else 100 if abs(l)<=100 else 1)
            seg[tuple(int(-500<=l+offsets[i]<=500) for i in range(len(V)))].append((l,weight))
        if not all(seg[h] for h in hist):continue
        models+=1
        mass={h:sum(w for _,w in seg[h]) for h in hist}
        normal=math.prod(mass[h]**n for h,n in hist.items())
        for j,s in enumerate(probe):
            for h,n in hist.items():
                p=Fraction(sum(w for l,w in seg[h] if -500<=l+s<=500),mass[h])
                scores[j]+=normal*n*(n-1)*p*(1-p)
    return models,scores

def audit_choice(seen,cache,reply,ops):
    # Reverse-distance check by breadth layers from every already paid checkpoint.
    # A phase histogram is represented as disjoint constant-mass integer segments.
    from math import lcm
    u,s,y,price=reply
    positions={sum(ops[int(a)] for a in w)%36000 for w in cache}
    depth=dict.fromkeys(positions,0);queue=list(positions)
    for k in queue:
        for v in ops:
            t=(k+v)%36000
            if t not in depth:depth[t]=depth[k]+1;queue.append(t)
    assert len(queue)==7200 and depth[y%36000]+1==price
    knots={-18000,18000,-100,0,1,101}
    for x in seen:
        knots.update([(a-x+18000)%36000-18000 for a in [-500,501]])
    hist=Counter(zip(*seen.values()));segments=defaultdict(list)
    for l,r in it.pairwise(sorted(knots)):
        signal=tuple(int(abs(math.remainder(l+x,36000))<=500) for x in seen)
        segments[signal].append((l,r,10000 if l==0 else 100 if abs(l)<=100 else 1))
    data=[]
    for tag,n in hist.items():
        assert segments[tag]
        if n<2:continue
        mass=sum((r-l)*w for l,r,w in segments[tag])
        data.append((segments[tag],mass,n*(n-1)))
    common=lcm(*(m*m for _,m,_ in data))
    def gain(x):
        value=0
        lo=(-500-x+18000)%36000-18000
        for spans,m,n in data:
            hit=0
            for l,r,w in spans:
                hit+=w*max(0,min(r,lo+1001)-max(l,lo))
                if lo+1001>18000:hit+=w*max(0,min(r,lo+1001-36000)-l)
            value+=n*hit*(m-hit)*(common//(m*m))
        return value
    best=gain(y)
    assert best>0
    assert all(gain(x)*price<=best*(1+d) for x,d in depth.items())

pairs=list(it.combinations(range(6),2))
def cut(v):return {k for k,(i,j) in enumerate(pairs) if v[i]!=v[j]}
def evaluate(proc,start,step,read):
    Q=[start];ids={start:0};E=[[-1]*3];V=[read(start)]
    known=cut(V[0])
    for i in range(39):
        x,j=divmod(i,3)
        if x>=len(Q) or len(known)==15:break
        y=step(Q[x],j)
        if y not in ids:
            ids[y]=len(Q);Q.append(y);E.append([-1]*3);V.append(read(y));known.update(cut(V[-1]))
        E[x][j]=ids[y]
    counts=Counter(trials=1)
    if len(known)==15 or all(-1 not in row for row in E):counts['settled']=1;return counts
    print(json.dumps(['rank',[V,E]]),file=proc.stdin,flush=True)
    policy=json.loads(proc.stdout.readline())
    j=policy['best'];C=policy['C']
    models,scores=verify(V,E,C)
    assert models==policy['models'] and scores==list(map(int,policy['weights']))
    assert scores.index(max(scores))==j
    # Reveal outcomes after the reply.
    gain=[len(cut(read(step(Q[x],a)))-known) for x,a in C]
    counts.update(active=1,unknown=15-len(known),fifo=gain[0],chosen=gain[j],oracle=max(gain),calls=2,fits=int(models>0))
    # Secondary evaluation. The primary choice is already sealed.
    def ask(tag,v):
        print(json.dumps([tag,v]),file=proc.stdin,flush=True)
        return json.loads(proc.stdout.readline())
    actual=set(known);cost=0
    if models==1:
        words=[''];seen=[]
        for i in range(39):
            x,a=divmod(i,3);y=E[x][a];w=words[x]+str(a)
            if y==len(words):words.append(w)
            seen.append([w,y,V[y]])
        cp=dict(zip(words,Q))
        question=ask('plan',dict(ops=policy['found'],rootbits=V[0],seen=seen))
        shifts=policy['found']
        observed={sum(shifts[int(a)] for a in w):bits for w,bits in zip(words,V)}
        while question is not None:
            audit_choice(observed,cp,question,shifts)
            counts['verified_plans']+=1
            u,s,offset,price=question
            assert price==len(s)+1
            prefix=u[:-len(s)] if s else u
            state=cp[prefix]
            for a in s:
                state=step(state,int(a));prefix+=a;cp[prefix]=state
            reply=read(state);observed[offset]=reply;cost+=price;actual.update(cut(reply))
            question=ask('reply',reply)
    else:
        # On an unmodelled trace, keep the FIFO closure algorithm.
        for i in range(39,30000):
            x,a=divmod(i,3)
            if x>=len(Q) or len(actual)==15:break
            y=step(Q[x],a);cost+=2
            if y not in ids:
                ids[y]=len(Q);Q.append(y);actual.update(cut(read(y)));cost+=1
    # Score against the complete reachable relation after the policy has stopped.
    universe={start};todo=[start];truth=set()
    for v in todo:
        truth.update(cut(read(v)))
        for a in range(3):
            target=step(v,a)
            if target not in universe:universe.add(target);todo.append(target)
    assert known<=actual<=truth
    counts.update(future=len(truth-known),recovered=len(actual-known),missed=len(truth-actual),extra_calls=cost)
    return counts

if __name__=='__main__':
    summary=defaultdict(Counter);delayed=defaultdict(Counter)
    with tempfile.TemporaryDirectory() as d:
        p=subprocess.Popen(['node','-e',JS],cwd=d,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env={'PATH':os.environ['PATH']})
        for label,start,step,read in cases():
            summary[label].update(evaluate(p,start,step,read))
            # Negative control: sealed three-command batches. The fourth command
            # exposes the actual terminal result. The sealed value persists.
            def report(w):
                if len(w)<4:return [0]*6
                x=start
                for a in w[:3]:x=step(x,a)
                return read(x)
            delayed[label].update(evaluate(p,(),lambda w,a:w+(a,) if len(w)<4 else w,report))
        p.stdin.close();assert p.wait()==0
    for k,v in summary.items():print('RESULT',k,dict(v))
    assert len(summary)==5 and sum(x['trials'] for x in summary.values())==108
    for k,v in delayed.items():
        print('RESULT delayed',k,dict(v))
        assert v['future']>0 and v['missed']==0
    print('RESULT total',dict(sum(summary.values(),Counter())))
