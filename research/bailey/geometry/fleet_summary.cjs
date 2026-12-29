const fs=require('node:fs'),assert=require('node:assert/strict')
const all=process.argv.slice(2).flatMap(f=>fs.readFileSync(f,'utf8').trim().split('\n').map(l=>JSON.parse(l)))
const sum=(a,f)=>a.reduce((s,r)=>s+f(r),0)
function summary(d,rows,base,test){
  if(!rows.length)return
  const n=sum(rows,r=>r[base].n)
  console.log('TRANSFER',d,base,test,JSON.stringify({n,sessions:rows.length,
    enabled:rows.filter(r=>r.enabled).length,
    before:Math.sqrt(sum(rows,r=>r[base].sse)/n),
    after:Math.sqrt(sum(rows,r=>r[test].sse)/n),
    wrongBefore:sum(rows,r=>r[base].wrong),wrongAfter:sum(rows,r=>r[test].wrong),
    correctBefore:sum(rows,r=>r[base].ok),correctAfter:sum(rows,r=>r[test].ok),
    wins:rows.filter(r=>r[test].sse<r[base].sse).length,
    losses:rows.filter(r=>r[test].sse>r[base].sse).length}))
}
for(const fraction of [.5,.25,.75,1/3,2/3]){
  const rows=all.filter(x=>x.fraction===fraction)
  assert.equal(new Set(rows.map(r=>r.dataset+'-'+r.robot)).size,45)
  summary(fraction,rows,'base','transfer')
  const use=rows.filter(r=>r.enabled)
  summary('active'+fraction,use,'base','transfer')
  if(fraction===.5){
    assert.equal(sum(rows,r=>r.base.n),96078)
    assert(Math.abs(sum(rows,r=>r.base.sse)-265425.86871071905)<.001)
    for(const kind of ['motion','depth'])summary('active',use,'base',kind)
    summary('continuous',use,'longBase','longTransfer')
  }
}
for(const r of all.filter(r=>r.enabled))console.log('DETAIL',JSON.stringify(r))

const pivot=all.filter(r=>r.fraction===.5 && r.enabled)
for(const r of pivot){
  const [a,b]=r.sensitivity
  assert(a.every((v,i)=>v.n===b[i].n&&v.offset===b[i].offset&&v.n>0))
  console.log('REFERENCE',r.dataset,r.robot,JSON.stringify(r.audit),JSON.stringify(r.sensitivity))
}
const case4=pivot.find(r=>r.dataset==='9'&&r.robot===4)
assert(case4.audit.peak.jump>.8 && case4.audit.peak.dt<.02)
assert.equal(case4.audit.bearings[0].large,18)
assert.equal(case4.audit.bearings[1].large,0)
// Prior peer-only replay at b7e6b704, run 52415224774. Retain the original score.
assert.equal(case4.longTransfer.n,1791)
assert(Math.abs(case4.longTransfer.sse-101902.6090400749)<1e-5)
