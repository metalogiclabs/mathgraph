const assert=require('node:assert/strict')
const {fit,adjust,projection}=require('./model.cjs')
const od=[[0,.2,1],[60,0,-.5],[120,0,0]]
const make=n=>Array.from({length:n},(_,i)=>({t:(i+1)/2,from:i/2,value:.6}))
assert.equal(adjust(fit(make(79),od),.2,1,'rate'),1)
const m=fit([...make(80),{from:59,t:61,value:1},{from:61,t:62,value:1}],od)
assert.equal(m.moving.n,80)
assert.equal(m.spin.n,1)
assert.equal(adjust(m,0,.5,'rate'),.5)
assert.equal(adjust(m,.2,-1,'rate'),-.6)
assert.equal(adjust(m,.3,-1,'rate'),-1)
assert.equal(adjust(m,.2,.8,'rate'),.8)
for(const depth of [true,false]){
  let z=new Map()
  for(let i=0;i<30;i++){
    const b=i%2?.5:0
    z.set(i*.25,[[depth?2*Math.cos(b):2,b]])
  }
  assert.equal(projection(z,[[0,0,1]]).use,depth)
}
