'use strict'
const fs=require('node:fs'), assert=require('node:assert/strict')
const {fit,adjust,projection}=require('./model.cjs')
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
const split=start+120*Math.ceil((end-start)/240)
const scans=new Map()
for(const [t,c,r,b] of raw){
  if(!allowed.has(c)||t<start||t>=split)continue
  if(!scans.has(t))scans.set(t,[])
  scans.get(t).push([r,b])
}
const train=od.filter(([t])=>t<split),votes=[]
calibrate(scans,train,false,true,v=>votes.push(v))
const model=fit(votes,train),depth=projection(scans,train)
const first=od.findIndex(([t])=>t>=split)
const controls=[[split,...od[first-1].slice(1)],...od.slice(first)]
const future=raw.filter(([t])=>t>=split)
const radial=future.map(([t,c,r,b])=>[t,c,r/Math.cos(b),b])
const estimates={}
function predict(kind,measurements){
  const cmd=controls.map(([t,v,w])=>[t,v,adjust(model,v,w,kind)])
  return replay(measurements,cmd,codes,'base')
}
estimates.base=replay(future,controls,codes,'base')
estimates.depth=replay(radial,controls,codes,'base')
for(const kind of ['gain','rate','curvature']){
  estimates[kind]=model.support?predict(kind,future):estimates.base
  estimates[kind+'Depth']=model.support?predict(kind,radial):estimates.depth
}
estimates.select=depth.use?estimates.rateDepth:estimates.rate
estimates.restricted=model.support&&depth.use?estimates.rateDepth:estimates.base
const gt=read(p+'Groundtruth')
const landmarks=new Map(read('Landmark_Groundtruth').map(([j,x,y])=>[j,[x,y]]))
const code=new Map(codes.map(([j,c])=>[c,j]))
// Direct measurement check. No EKF state or estimated pose enters this score.
let ref={n:0,raw:0,depth:0,opposite:0,improved:0,edge:0,er:0,ed:0}
let i=0
for(const [t,c,r,b] of future){
  if(!allowed.has(c))continue
  while(gt[i+1]&&gt[i+1][0]<=t)i++
  const u=gt[i],v=gt[i+1]
  if(!v||u[0]>t||v[0]-u[0]>.25)continue
  const f=(t-u[0])/(v[0]-u[0]),[x,y]=landmarks.get(code.get(c))
  const d=Math.hypot(x-u[1]-f*(v[1]-u[1]),y-u[2]-f*(v[2]-u[2]))
  const dr=Math.abs(d-r),dd=Math.abs(d-r/Math.cos(b))
  ref.n++;ref.raw+=dr;ref.depth+=dd;ref.opposite+=Math.abs(d-r*Math.cos(b))
  if(dd<dr)ref.improved++
  if(Math.abs(b)>=.4){ref.edge++;ref.er+=dr;ref.ed+=dd}
}
const out={dataset,robot,model,depthTest:depth,ref}
for(const [name,r] of Object.entries(estimates)){
  const s=score(r.trace,gt)
  out[name]={...s,wrong:r.counts.wrong,ok:r.counts.ok,added:r.counts.added}
  assert.equal(s.n,out.base.n)
  if(name==='rateDepth'||name==='base'||name==='select'){
    const groups=new Map()
    for(const z of r.trace){
      if(!groups.has(z[0]))groups.set(z[0],[])
      groups.get(z[0]).push(z)
    }
    out[name].episodes=[...groups.values()].map(g=>{
      try{const w=score(g,gt);return [w.n,w.sse]}
      catch(e){if(e.message!=='missing Vicon score')throw e;return [0,0]}
    })
    assert.equal(out[name].episodes.reduce((a,z)=>a+z[0],0),s.n)
    assert(Math.abs(out[name].episodes.reduce((a,z)=>a+z[1],0)-s.sse)<1e-6)
  }
}
console.log(JSON.stringify(out))
