'use strict'
const fs=require('node:fs'),assert=require('node:assert/strict')
const data=process.argv.slice(2).flatMap(f=>fs.readFileSync(f,'utf8').trim().split('\n').map(l=>JSON.parse(l)))
for(const fraction of [.5,.25,.75,1/3,2/3]){
  const runs=data.filter(r=>r.fraction===fraction)
  assert.equal(new Set(runs.map(r=>r.dataset+'-'+r.robot)).size,45)
  for(const m of ['orig','steady','countOnly','guarded','live']){
    let n=0,sse=0,wrong=0,ok=0,wins=0,losses=0
    for(const r of runs){
      const d=r[m]
      n+=d.n;sse+=d.sse;wrong+=d.wrong;ok+=d.ok
      wins+=Number(d.sse<r.orig.sse);losses+=Number(d.sse>r.orig.sse)
    }
    if(fraction===.5){
      assert.equal(n,96078)
      if(m==='orig')assert(Math.abs(sse-265425.86871071905)<.001)
      if(m==='steady')assert(Math.abs(sse-93632.84265891388)<.001)
    }
    console.log('RESULT',fraction,m,JSON.stringify({n,rmse:Math.sqrt(sse/n),wrong,ok,wins,losses}))
  }
}
for(const r of data)if(r.choice.gain!==1)console.log('ACTIVE',JSON.stringify(r))
