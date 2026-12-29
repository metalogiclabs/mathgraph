import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const cc=process.argv[2]
const read=f=>JSON.parse(readFileSync(f))
const plans=read(cc+'.plans'), {test,horizons,verification}=read(cc+'.json')
assert.equal(plans.length,100)
const median=a=>{assert.equal(a.length,15);return a.slice().sort((a,b)=>a-b)[7]}
for(const [h,R] of horizons.entries()){
  let results=[]
  for(const [i,{pilot,common,costs,decisions,model}] of plans.entries()){
    let [k,p,fee]=decisions[h]
    let work=BigInt(pilot[0])*BigInt(R)/16384n
    let target=6n*work<=10000000000n?0:3n*work<=10000000000n?1:2
    assert.equal(k,target)
    let min=100*pilot[0],choice=0
    for(let j=1;j<=k;j++)if(103*pilot[j]<min){min=103*pilot[j];choice=j}
    assert.equal(choice,p)
    assert(fee>=costs.slice(0,k+1).reduce((a,b)=>a+b))
    const duration=j=>(median(test[0][i][j])+median(test[1][i][j]))/32768*R
    let d=duration(0),v=duration(p)
    results.push({k,p,model,d,v,common,fee})
  }
  for(const type of ['all','av1','haar']){
    const rows=results.filter(x=>type=='all'||(x.model=='av1'?'av1':'haar')==type)
    const sum=f=>rows.reduce((t,x)=>t+f(x),0)
    const base=sum(x=>x.d),chosen=sum(x=>x.v),shared=sum(x=>x.common)
    const extra=sum(x=>x.fee)+verification*rows.length/100
    const counts=key=>[0,1,2].map(j=>sum(x=>+(x[key]==j))).join('/')
    const fmt=x=>x.toFixed(5)
    console.log('stats',cc,R,type,'budgets',counts('k'),'picks',counts('p'),'wins/losses',sum(x=>+(x.d>x.v)),sum(x=>+(x.d<x.v)),'run',fmt(base/chosen),'incremental_s',fmt(extra/1e9),'direct_s',fmt((base+shared)/1e9),'net',fmt((base+shared)/(chosen+shared+extra)),'cached',fmt(base/(chosen+extra)))
  }
}
