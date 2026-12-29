import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
let read=f=>JSON.parse(readFileSync(f))
const {cases,nodes,root}=read('policy.json')
const {test,arm,cc,loadtime}=read('timings.json')
const deploy=read('deployment.json'),plans=read('plans.json')
const setup=Number(readFileSync('setup.ns'))
assert.equal(plans.length,100)
assert.equal(deploy.length,100)
let sum=a=>a.reduce((x,y)=>x+y,0)
// Enumerate the distinct cost alternatives by a bottom-up table on prefix strings.
const tab=new Map()
for(let d=5;d>=0;d--)for(let j=0;j<2**d;j++){
  let k=d?j.toString(2).padStart(d,'0'):''
  let rows=cases.filter(r=>r[0].join('').startsWith(k))
  assert.equal(rows.length,2**(6-d))
  let v=[2,3].map(i=>sum(rows.map(r=>r[i])))
  if(d<5)v.push(1000*sum(rows.map(r=>r[1]))+tab.get(k+'0').v+tab.get(k+'1').v)
  tab.set(k,{v:Math.min(...v),act:v.indexOf(Math.min(...v))})
}
function route(bits){
  let key='',path=[],j=root
  while(tab.get(key).act===2){
    let d=key.length
    assert.equal(nodes[j][0],d)
    j=nodes[j][1+bits[d]]
    path.push([d,bits[d]])
    key+=bits[d]
  }
  assert.deepEqual(nodes[j],[tab.get(key).act])
  return [nodes[j][0],path]
}
for(let [bits] of cases)route(bits)
function signature(i){
  let [a,b,c]=nodes[i]
  return b===undefined?String(a):a+'('+signature(b)+','+signature(c)+')'
}
assert.equal(new Set(nodes.map((_,i)=>signature(i))).size,nodes.length)
console.log('verified',tab.get('').v,nodes.length,cc,arm,setup)
let median=a=>{assert.equal(a.length,15);return a.slice().sort((a,b)=>a-b)[7]}
const R=[1e6,1e8,1e9,1e10]
for(let scenario of [-1,0,1,2,3]){
  let direct=0,full=0,v5=loadtime,skip=0,benefit=0,harm=0,probes=0
  for(let [i,p] of plans.entries()){
    let h=scenario<0?p.h:scenario
    let [act,path,gate]=scenario<0?p.decision:p.uniform[h]
    assert.deepEqual([act,path],route([+(h>=2),+arm,+(cc==='clang++'),+(p.model!=='av1'),h%2]))
    if(scenario<0){
      let original={...p}
      delete original.uniform
      if(!act)for(let x of ['pilot','fees','winner'])delete original[x]
      assert.deepEqual(deploy[i],original)
    }
    let costs=p.pilot.map((x,j)=>x*(j?103:100))
    assert.equal(p.winner,costs.indexOf(Math.min(...costs)))
    let time=j=>R[h]*(median(test[0][i][j])+median(test[1][i][j]))/32768
    let d=p.common+time(0),f=p.common+sum(p.fees)+time(p.winner)
    let cost=gate+(act?f:d)
    direct+=d;full+=f;v5+=cost
    skip+=1-act;probes+=path.length
    if(act&&cost<d)benefit++
    if(act&&cost>d)harm++
  }
  let vals=[direct,full,v5,v5+setup].map(x=>(x/1e9).toFixed(6))
  console.log('stats',scenario<0?'mixed':R[scenario],'skip',skip,'fields',probes,'fundedWinsLosses',benefit,harm,'seconds',...vals,'coldVsDirectFull',...[direct,full].map(x=>(x/(v5+setup)).toFixed(6)),'warm',...[direct,full].map(x=>(x/v5).toFixed(6)))
}
