'use strict'
const fs=require('node:fs'), assert=require('node:assert/strict')
const {select}=require('./policy.cjs')
const {replay,score}=require('../field/field.cjs')
const [root,dataset,robot]=process.argv.slice(2)
function read(name){
  return fs.readFileSync(root+'/'+name+'.dat','utf8').trim().split('\n')
    .filter(l=>l.trim()&&!l.trim().startsWith('#')).map(l=>l.trim().split(/\s+/).map(Number))
    .sort((a,b)=>a[0]-b[0])
}
const p='Robot'+robot+'_'
const od=read(p+'Odometry'), raw=read(p+'Measurement'), codes=read('Barcodes')
const allowed=new Set(codes.filter(([j])=>j>=6).map(r=>r[1]))
const start=od[0][0],end=Math.min(od.at(-1)[0],raw.at(-1)[0])
const calibrate=require('../field/gain.cjs')
const monitor=require('./recent.cjs')
const anonymous=new Map()
for(const [t,c,r,b] of raw){
  if(!allowed.has(c)||t<start||t>end)continue
  if(!anonymous.has(t))anonymous.set(t,[])
  anonymous.get(t).push([r,b])
}
const votes=[]
calibrate(anonymous,od,false,true,v=>votes.push(v))
function prepare(fraction){
  const split=start+120*Math.ceil((end-start)*fraction/120)
  if(split>=end)return null
  const scans=new Map()
  for(const [t,c,r,b] of raw){
    if(!allowed.has(c)||t<start||t>=split)continue
    if(!scans.has(t))scans.set(t,[])
    scans.get(t).push([r,b])
  }
  const choice=select(scans,od.filter(([t])=>t<split),split)
  const future=raw.filter(([t])=>t>=split)
  const first=od.findIndex(([t])=>t>=split)
  const controls=[[split,...od[first-1].slice(1)],...od.slice(first)]
  function run(g){return replay(future,controls.map(([t,v,w])=>[t,v,w*g]),codes,'base')}
  const base=run(1),candidate=choice.gain===1?base:run(choice.gain)
  let recent=base,changes=0
  if(choice.countOnly!==1){
    const now=monitor(votes,choice.countOnly)
    let previous=1
    const adjusted=controls.map(([t,v,w])=>{
      const scale=now(t)
      if(previous!==scale)changes++
      previous=scale
      return [t,v,w*scale]
    })
    recent=replay(future,adjusted,codes,'base')
  }
  return {fraction,choice,base,candidate,recent,changes}
}
const predictions=[.5,.25,.75,1/3,2/3].map(prepare).filter(Boolean)
const gt=read(p+'Groundtruth')
for(const {fraction,choice,base,candidate,recent,changes} of predictions){
  const get=r=>({...score(r.trace,gt),wrong:r.counts.wrong,ok:r.counts.ok})
  const orig=get(base),steady=get(candidate)
  const live=get(recent)
  assert.equal(orig.n,live.n)
  assert.equal(orig.n,steady.n)
  console.log(JSON.stringify({dataset,robot,fraction,choice,orig,steady,live,changes,
    countOnly:choice.countOnly===1?orig:steady,guarded:choice.guarded===1?orig:steady}))
}
