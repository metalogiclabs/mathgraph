'use strict'
const assert=require('node:assert/strict')
const {decide,select}=require('./policy.cjs')
const cells=[0,1,2,3].map(i=>Array.from({length:20},()=>({
  t:i<2?1:3,angle:i%2?1:-1,value:.6})))
assert.equal(decide(.6,cells.flat(),2).guarded,.6)
for(const i of [0,1,2,3]){
  const few=structuredClone(cells)
  few[(i+1)%4].push({...few[(i+1)%4][0]})
  few[i].pop()
  const decision=decide(.6,few.flat(),2)
  assert.equal(decision.guarded,1)
  assert.equal(decision.countOnly,.6)
  const tie=structuredClone(cells)
  for(let k=0;k<10;k++)tie[i][k].value=1
  assert.equal(decide(.6,tie.flat(),2).guarded,1)
}
assert.equal(select(new Map(),[[0,0,0]],100).guarded,1)
assert.throws(()=>decide(.5,[{value:NaN,t:1,angle:1}],2))

const monitor=require('./recent.cjs')
const votes=Array.from({length:40},(_,i)=>({t:i,value:i<20?.6:1}))
const control=monitor(votes,.6)
assert.equal(control(19+.15),1)
assert.equal(control(19+.16),.6)
assert.equal(control(28+.16),.6)
assert.equal(control(29+.16),1)
assert.throws(()=>control(0),/nonmonotone/)
const all=monitor(votes,.6)
for(let t=0;t<41;t+=.125){
  assert.equal(all(t),monitor(votes.filter(v=>v.t+.15<t),.6)(t))
}
