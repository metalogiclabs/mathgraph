const fs=require('node:fs'),assert=require('node:assert/strict')
const result=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f,'utf8')))
assert.equal(new Set(result.map(r=>r.dataset+'-'+r.robot)).size,45)
for(const partition of ['pilot','holdout','all',1,2,3,4,5,6,7,8,9]){
  const group=result.filter(r=>partition==='all'||(typeof partition==='number'?
    +r.dataset===partition:(r.dataset==='1'&&r.robot==='1')===(partition==='pilot')))
  for(const m of ['base','drop','anonymous','combined','tagged','steady','steadyDrop']){
    const sum=Object.fromEntries(Object.keys(group[0][m]).map(k=>[k,
      group.reduce((a,x)=>a+x[m][k],0)]))
    const wins=group.filter(x=>x[m].sse<x.base.sse).length
    const losses=group.filter(x=>x[m].sse>x.base.sse).length
    console.log('FIELD',partition,m,JSON.stringify({...sum,wins,losses,rmse:Math.sqrt(sum.sse/sum.n)}))
  }
}
