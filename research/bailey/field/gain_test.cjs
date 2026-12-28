const calibrate=require('./gain.cjs')
const assert=require('node:assert/strict')
let scans=[],od=[]
for(let i=0;i<30;i++){
  od.push([i,0,1])
  scans.push([i,[[2,.13]]],[i+.25,[[2,-.02]]])
}
for(const stable of [false,true]){
  assert(Math.abs(calibrate(scans,od,false,stable).gain-.6)<1e-10)
  assert.equal(calibrate(scans.slice(0,10),od,false,stable).gain,1)
  const ambiguous=scans.map(([t,z])=>[t,z.concat(z)])
  assert.equal(calibrate(ambiguous,od,false,stable).gain,1)
}
