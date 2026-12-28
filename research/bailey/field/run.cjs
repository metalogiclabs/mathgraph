'use strict'
const {replay,score}=require('./field.cjs')
const fs=require('node:fs'),assert=require('node:assert/strict')
const [root,dataset,robot]=process.argv.slice(2)
const modes=['base','drop','best','bit']
function read(name){
  return fs.readFileSync(root+'/'+name+'.dat','utf8').trim().split('\n')
    .filter(l=>l.trim()&&!l.trim().startsWith('#')).map(l=>l.trim().split(/\s+/).map(Number))
}
const prefix='Robot'+robot+'_'
const codes=read('Barcodes')
const raw=read(prefix+'Measurement')
const od=read(prefix+'Odometry').sort((a,b)=>a[0]-b[0])
assert.equal(new Set(codes.map(r=>r[1])).size,codes.length)
const unknown=raw.filter(r=>!codes.some(c=>c[1]===r[1])).length
function save(x,P,scan,proposals,sequence){
  const ids=proposals.map(q=>q.g?q.g.j+1:q.add?-1:0)
  const matched=ids.filter(id=>id>0)
  const excess=matched.length-new Set(matched).size
  if(excess===0 && sequence%100!==0)return
  const z=scan.flatMap(([r,b])=>[r,b])
  const data=[x.length,scan.length,excess,...x,...P.flatMap((_,j)=>P.map(row=>row[j])),...z,...ids]
  fs.appendFileSync(process.env.PROBES+'/'+dataset+'-'+robot+'.txt',data.join(' ')+'\n')
}
const inputs=modes.map(mode=>replay(raw,od,codes,mode,mode==="base"&&process.env.PROBES?save:null))
const gt=read(prefix+'Groundtruth').sort((a,b)=>a[0]-b[0])
let out={dataset,robot,unknown}
for(let i=0;i<modes.length;i++){
  let {counts:c,trace}=inputs[i]
  assert.equal(c.rows,c.added+c.dropped+c.wrong+c.ok+c.veto+c.lost)
  assert(c.floor<=c.conflictWrong)
  if(i===3)assert.equal(c.lost,0)
  out[modes[i]]={...c,...score(trace,gt)}
  assert.equal(out[modes[i]].n,out.base.n)
}
console.log(JSON.stringify(out))
