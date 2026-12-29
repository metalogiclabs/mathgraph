import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const load=f=>JSON.parse(readFileSync(f))
const jobs=load('tasks.json'),answers=load('answers.json')
assert.equal(jobs.length,answers.length)
let stats={},checked=0
for(let ix=0;ix<jobs.length;ix++){
  const {kind,rows,setup,price,uses,loss}=jobs[ix], ans=answers[ix]
  let audit=0
  const worlds=rows.map((_,i)=>i)
  const stop=s=>Math.min(...loss[0].map((_,a)=>Math.max(...s.map(i=>loss[i][a]))))
  const parts=(s,q)=>[...new Set(s.map(i=>rows[i][q]))].map(x=>s.filter(i=>rows[i][q]===x))
  const base=stop(worlds)*uses
  let best=Infinity,k=Infinity,fixed=Infinity,seen=new Set()
  // Independent budget feasibility. A question is consumed once per path.
  let memo=new Map()
  function feasible(s,mask,b){
    if(b<0)return false
    const key=[mask,b,...s].join(',')
    if(memo.has(key))return memo.get(key)
    audit++
    let ok=loss[0].some((_,a)=>s.every(i=>loss[i][a]<=b))
    for(let j=0;!ok && j<price.length;j++)if((mask>>j)&1){
      if(price[j]>b)continue
      const cells=parts(s,j)
      ok=cells.length>1 && cells.every(t=>feasible(t,mask^(1<<j),b-price[j]))
    }
    memo.set(key,ok)
    return ok
  }
  for(const [menu,v] of ans.menuValues){
    const mask=menu.reduce((m,j)=>m|(1<<j),0)
    assert(mask>=0&&mask<2**price.length&&!seen.has(mask))
    seen.add(mask)
    assert(feasible(worlds,mask,v)&&!feasible(worlds,mask,v-1))
    checked++
    const fee=menu.reduce((x,j)=>x+setup[j],0)
    const cost=fee+uses*v
    if(cost<best || (cost===best&&menu.length<k)){best=cost;k=menu.length}
    let cells=[worlds]
    for(const j of menu)cells=cells.flatMap(s=>parts(s,j))
    fixed=Math.min(fixed,fee+uses*(menu.reduce((x,j)=>x+price[j],0)+Math.max(...cells.map(stop))))
  }
  assert.equal(seen.size,2**price.length)
  assert.equal(ans.total,best)
  assert.equal(ans.menu.length,k)
  const actual=worlds.map(i=>{
    let node=ans.tree,c=0
    while(node[0]==='ask'){
      const j=node[1]
      assert(ans.menu.includes(j))
      c+=price[j]
      node=node[2].find(([a])=>a===rows[i][j])[1]
    }
    return c+loss[i][node[1]]
  })
  assert.equal(Math.max(...actual),ans.run)
  assert.equal(uses*ans.run+ans.menu.reduce((a,j)=>a+setup[j],0),best)
  assert(best<=fixed&&fixed<=base)
  if(ix<7){console.log('example',kind,uses,base,best,ans.menu.join(','),ans.tree.slice(0,2).join(','),fixed);continue}
  const s=stats[kind]??={wins:0,skip:0,adaptive:0,paid:0,base:0,best:0,fixed:0,planning:0,audit:0}
  s.wins+=+(best<base);s.skip+=+(k===0);s.adaptive+=+(best<fixed)
  s.paid+=+(best+ans.planUnits+audit<base)
  s.base+=base;s.best+=best;s.fixed+=fixed;s.planning+=ans.planUnits;s.audit+=audit
}
console.log('summary menus',checked)
for(let key in stats)console.log('summary',key,JSON.stringify(stats[key]))
console.log('receipt digest',createHash('sha256').update(JSON.stringify([jobs,answers,stats])).digest('hex'))
