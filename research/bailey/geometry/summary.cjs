const fs=require('node:fs'),assert=require('node:assert/strict')
const all=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f,'utf8')))
assert.equal(new Set(all.map(r=>r.dataset+'-'+r.robot)).size,45)
const sum=(rows,f)=>rows.reduce((a,r)=>a+f(r),0)
assert.equal(sum(all,r=>r.base.n),96078)
assert(Math.abs(sum(all,r=>r.base.sse)-265425.86871071905)<.001)
for(const [d,rows] of Object.entries({all,other:all.filter(r=>r.dataset!=='9'),nine:all.filter(r=>r.dataset==='9')})){
  const ref=Object.fromEntries(Object.keys(rows[0].ref).map(k=>[k,sum(rows,r=>r.ref[k])]))
  console.log('RANGE',d,JSON.stringify(ref))
  for(const name of ['base','depth','gain','gainDepth','rate','rateDepth','curvature','curvatureDepth','select','restricted']){
    const rmse=Math.sqrt(sum(rows,r=>r[name].sse)/sum(rows,r=>r[name].n))
    console.log('METRIC',d,name,rmse,sum(rows,r=>r[name].wrong),sum(rows,r=>r[name].ok),
      rows.filter(r=>r[name].sse<r.base.sse).length,rows.filter(r=>r[name].sse>r.base.sse).length)
  }
}
