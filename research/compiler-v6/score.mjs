import assert from 'node:assert/strict'
import fs from 'node:fs'
const read=f=>JSON.parse(fs.readFileSync(f))
const policy=read('policy.json'),prices=JSON.parse(fs.readFileSync('prices.json','utf8').replace(/\d+/g,x=>'"'+x+'"'))
const outcomes=prices.map(([a,b])=>+(BigInt(b)<BigInt(a)))
const bit=(x,i)=>x>>(4-i)&1
function path(x){
  let t=policy,p=[]
  while(Array.isArray(t)){
    let i=t[0],v=bit(x,i)
    p.push([i,v])
    t=t[1+v]
  }
  assert.equal(t,outcomes[x])
  return [t,p]
}
// Independent bottom-up dynamic program on ternary patterns.
let table=new Map()
for(let k=0;k<243;k++){
  let mask=k.toString(3).padStart(5,'0')
  let xs=outcomes.map((_,i)=>i).filter(x=>[...mask].every((c,i)=>c==='2'||+c===bit(x,i)))
  if(new Set(xs.map(x=>outcomes[x])).size===1){table.set(mask,[0,0]);continue}
  let a=Infinity,b=Infinity
  for(let i=0;i<5;i++)if(mask[i]==='2'){
    const [l,r]=[0,1].map(v=>table.get(mask.slice(0,i)+v+mask.slice(i+1)))
    a=Math.min(a,1+l[0]+r[0])
    b=Math.min(b,1+Math.max(l[1],r[1]))
  }
  table.set(mask,[a,b])
}
assert.deepEqual(table.get('22222'),[5,4])
for(let x=0;x<32;x++)path(x)
const plans=read('plans.json'),dep=read('deployment.json'),hs=read('horizons.json')
const {arm,cc,test,loadtime,pilotcost}=read('timings.json')
const proof=Number(fs.readFileSync('setup.ns'))
assert.equal(plans.length,100)
assert.equal(dep.length,100)
const jobs=read('jobs.json')
assert.deepEqual(jobs.map(j=>j.slice(0,2)),plans.map(p=>[p.model,p.index]))
assert.equal(new Set(jobs.map(j=>JSON.stringify(j.slice(0,3)))).size,100)
assert.equal(new Set(jobs.map(j=>JSON.stringify(j[3]))).size,100)
const med=a=>{assert.equal(a.length,15);return a.slice().sort((a,b)=>a-b)[7]}
const sum=a=>a.reduce((x,y)=>x+y,0)
function report(label,list,measured){
  let base=0,full=pilotcost,v6=loadtime,one=0,funds=0,ref=0,diff=0,won=0,lost=0
  for(let [i,h,decision] of list){
    let p=plans[i]
    let [act,trace,fee,rule,rf]=decision
    let x=(h>>1)*16+(+arm)*8+(cc==='clang++'?4:0)+(p.model==='av1'?0:2)+(h%2)
    assert.deepEqual([act,trace],path(x))
    assert.equal(rule,+(h>=2))
    let pilot=p.pilot.map((x,j)=>x*(j?103:100))
    assert.equal(p.winner,pilot.indexOf(Math.min(...pilot)))
    let time=j=>[1e6,1e8,1e9,1e10][h]*sum(test.map(t=>med(t[i][j])))/32768
    let [d,f]=measured||[time(0),time(p.winner)]
    d+=p.common;f+=p.common+sum(p.fees)
    base+=d;full+=f
    v6+=fee+(act?f:d);one+=rf+(rule?f:d)
    funds+=act;ref+=rule
    if(act!==rule){diff++;if((act?f:d)<(rule?f:d))won++;else lost++}
  }
  if(funds)v6+=pilotcost
  if(ref)one+=pilotcost
  const cold=v6+proof
  console.log('stats',label,'fund',funds,ref,'disagree',diff,won,lost,'seconds',...[base,full,one,v6,cold].map(v=>(v/1e9).toFixed(8)),'vsRuleColdWarm',...([one/cold,one/v6].map(x=>x.toFixed(7))))
}
for(let [i,p] of plans.entries()){
  let q={...p}
  delete q.uniform
  if(!q.decision[0])for(let k of ['winner','fees','pilot'])delete q[k]
  assert.deepEqual(dep[i],q)
  assert.equal(p.h,hs[i])
}
console.log('verified',arm,cc,proof)
report('mixed',plans.map((p,i)=>[i,p.h,p.decision]))
for(let h=0;h<4;h++)report('h'+h,plans.map((p,i)=>[i,h,p.uniform[h]]))
let {i,data}=read('counted.json')
assert.equal(i,plans.findIndex(p=>p.model!=='av1'))
let raw=[0,1].map(k=>{
  let rows=data.filter(x=>x[0]===k)
  assert.equal(sum(rows.map(x=>x[1]))*256,1e9)
  return sum(rows.map(x=>x[2]))
})
if(!plans[i].winner)raw=[sum(raw)/2,sum(raw)/2]
report('counted',[[i,2,plans[i].uniform[2]]],raw)
