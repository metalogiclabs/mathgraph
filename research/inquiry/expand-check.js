// Independent semantics, no imports from the solver. Budget-bounded search
// uses ALL words including those the Python solver prunes.
const fs=require('fs'),assert=require('assert').strict
const read=p=>fs.readFileSync(p,'utf8').trim()
const models=JSON.parse(read('public.json')), [seed,key]=JSON.parse(read('secret.json'))
const plans=read('plans').split('\n').map(x=>JSON.parse(x))

const counts={}
assert.equal(models.length,72);assert.equal(plans.length,72)
for(let [i,d] of models.entries()){
 const robot=d.domain==='robot',plan=plans[i],h=key[i]
 const words=Array.from({length:2**(plan.depth+1)-2},(_,i)=>(i+2).toString(2).slice(1))
 function readModel(w,p){
  if(robot){
   let x=0,y=0
   for(let c of p){
    if(c==='0')x++;else y++
    if(x>d.end||y>d.end||d.cells.some(([a,b],j)=>x===a&&y===b&&(w&(1<<j))))return 0
   }
   return 1
  }
  if(d.domain==='software')return +d.tokens.some((t,j)=>(w&(1<<j))&&new RegExp(t).test(p))
  let x=typeof p==='string'?parseInt('1'+p,2):p
  let v=d.offset.reduce((s,c,j)=>s+(c+((w>>j&1)?1:-1))*x**(4-j),0)
  return ((v%d.prime+d.prime)%d.prime)%2
 }
 const all=Array.from({length:32},(_,j)=>j)
 const B=all.filter(w=>['0','1'].every(p=>readModel(w,p)===readModel(d.base,p)))
 assert(B.includes(h));assert.deepEqual([...plan.worlds].sort((x,y)=>x-y),B)
 const sensor=(w,p)=>d.domain==='math'&&parseInt('1'+p,2)%d.prime===d.target||d.domain==='software'&&p===d.target?0:readModel(w,p)
 let R=words.map(p=>all.map(w=>sensor(w,p)))
 const G=all.map(w=>robot?+Array.from({length:4**d.end},(_,k)=>k.toString(2).padStart(2*d.end,'0')).some(p=>readModel(w,p)):readModel(w,d.target))
 const bad=B.filter(w=>G[w]!==G[d.base])
 const bit=w=>(w^d.base).toString(2).replaceAll('0','').length
 if(bad.length){
   assert(bad.includes(plan.conflict));assert.equal(bit(plan.conflict),Math.min(...bad.map(bit)))
 }else assert.equal(plan.conflict,null)
 const memo=new Map()
 function can(S,b){
  if(S.every(w=>G[w]===G[S[0]]))return true
  if(b<2)return false
  let k=S.join()+':'+b
  if(!memo.has(k))memo.set(k,R.some((r,j)=>{
   let cost=words[j].length
   if(cost>b)return false
   let A=S.filter(w=>r[w]),C=S.filter(w=>!r[w])
   return A.length&&C.length&&can(A,b-cost)&&can(C,b-cost)
  }))
  return memo.get(k)
 }
 let s=counts[d.domain]??={cases:0,gaps:0,multiEdit:0,impossible:0,zero:0,solved:0,nominalWrong:0,hiddenCorrect:0,worlds:0,states:0,cost:0}
 assert([4,5,6].includes(plan.depth))
 assert.equal(plan.barriers.length,plan.depth-4+Number(!plan.solution[0]))
 plan.barriers.forEach(([depth,[x,y]],j)=>{
    assert(depth===4+j&&B.includes(x)&&B.includes(y)&&G[x]!==G[y])
    assert(words.every(p=>p.length>depth||sensor(x,p)===sensor(y,p)))
 })
 if(plan.depth>4){
    console.log('EXTEND',i,d.domain,plan.depth,plan.solution[0]?.[0]??'refuse')
    if(plan.solution[0])s.recovered=(s.recovered||0)+1
 }
 s.cases++;s.states+=plan.beliefs.length
 if(G[h]!==G[d.base])s.nominalWrong++
 if(bad.length){s.gaps++;if(bit(plan.conflict)>1)s.multiEdit++}
 for(let [j,A] of plan.beliefs.entries()){
   let a=plan.solution[j]
   if(!a){
    assert(A.some(u=>A.some(v=>G[u]!==G[v]&&R.every(r=>r[u]===r[v]))))
   }else{
    assert(can(A,a[0]));if(a[0])assert(!can(A,a[0]-1))
    if(!a[0])assert(A.every(w=>G[w]===a[2]))
    else{
      let [p,next]=plan.menus[j][a[1]],r=R[words.indexOf(p)]
      for(let w of A){
        let t=next[r[w]]
        assert.deepEqual(plan.beliefs[t],A.filter(v=>r[v]===r[w]))
        assert(plan.solution[t][0]+p.length<=a[0])
      }
    }
   }
 }
 const root=plan.solution[0]
 if(!root){
   let [u,v]=plan.twin
   assert(B.includes(u)&&B.includes(v)&&G[u]!==G[v]&&R.every(r=>r[u]===r[v]))
   s.impossible++;continue
 }
 if(!root[0])s.zero++;else s.solved++
 s.cost+=root[0]
 for(let w of B){
   let j=0
   while(plan.solution[j][0]){
     let [p,t]=plan.menus[j][plan.solution[j][1]]
     j=t[sensor(w,p)]
   }
   assert.equal(plan.solution[j][2],G[w]);s.worlds++;if(w===h)s.hiddenCorrect++
 }
}
console.log('RESULT',JSON.stringify(counts))
