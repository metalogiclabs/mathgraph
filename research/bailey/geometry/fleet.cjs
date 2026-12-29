'use strict'
const fs=require('node:fs'), assert=require('node:assert/strict')
const {fit,projection}=require('./model.cjs')
const {replay,score}=require('../field/field.cjs')
const calibrate=require('../field/gain.cjs')
const transfer=require('./transfer.cjs')
const [root,dataset]=process.argv.slice(2)
function read(name){
  return fs.readFileSync(root+'/'+name+'.dat','utf8').trim().split('\n')
    .filter(l=>l.trim()&&!l.trim().startsWith('#')).map(l=>l.trim().split(/\s+/).map(Number))
    .sort((a,b)=>a[0]-b[0])
}
const codes=read('Barcodes')
const allowed=new Set(codes.filter(([j])=>j>=6).map(r=>r[1]))
const robots=[1,2,3,4,5].map(robot=>{
  const p='Robot'+robot+'_'
  const od=read(p+'Odometry'),raw=read(p+'Measurement')
  return {robot,p,od,raw,start:od[0][0],end:Math.min(od.at(-1)[0],raw.at(-1)[0])}
})
function learn({robot,od,raw,start},cut){
  const scans=new Map()
  for(const [t,c,r,b] of raw){
    if(!allowed.has(c)||t<start||t>=cut)continue
    if(!scans.has(t))scans.set(t,[])
    scans.get(t).push([r,b])
  }
  const train=od.filter(([t])=>t<cut),votes=[]
  calibrate(scans,train,false,true,v=>votes.push(v))
  return {robot,...fit(votes,train),...projection(scans,train)}
}
function trial(fraction){
  const splits=robots.map(({start,end})=>start+120*Math.ceil((end-start)*fraction/120))
  const cut=Math.min(...splits)
  const fits=robots.map(r=>learn(r,cut))
  return robots.map(({robot,p,od,raw},i)=>{
    const split=splits[i],x=transfer(fits,robot)
    assert(cut<=split && !x.donors.includes(robot))
    const first=od.findIndex(([t])=>t>=split)
    assert(first>0)
    const cmd=[[split,...od[first-1].slice(1)],...od.slice(first)]
    const z=raw.filter(([t])=>t>=split)
    const corrected=cmd.map(([t,v,w])=>[t,v,x.turn(v,w)])
    const radial=z.map(([t,c,r,b])=>[t,c,r/Math.cos(b),b])
    const run=(m,u,period=120)=>replay(m,u,codes,'base',undefined,period)
    const base=run(z,cmd)
    const results={base,transfer:x.enabled?run(radial,corrected):base}
    if(x.enabled){
      results.motion=run(z,corrected)
      results.depth=run(radial,cmd)
      if(fraction===.5){
        const span=cmd.at(-1)[0]-split+1
        results.longBase=run(z,cmd,span)
        results.longTransfer=run(radial,corrected,span)
      }
    }
    return {dataset,robot,p,fraction,donors:x.donors,enabled:x.enabled,results}
  })
}
const frozen=[.5,.25,.75,1/3,2/3].flatMap(trial)
for(const {p,robot} of robots){
  const gt=read(p+'Groundtruth')
  for(const {dataset,donors,enabled,fraction,results} of frozen.filter(r=>r.robot===robot)){
    const out={dataset,robot,fraction,donors,enabled}
    if(results.longBase){
      const {audit,sensitivity}=require('./anchor.cjs')
      const inf=robots.find(x=>x.robot===robot)
      out.audit=audit(gt,results.longBase.trace[0][0],inf.od,inf.raw,read('Landmark_Groundtruth'),codes)
      out.sensitivity=[results.longBase,results.longTransfer].map(r=>sensitivity(r.trace,gt))
    }
    for(const [k,r] of Object.entries(results)){
      const s=score(r.trace,gt)
      out[k]={...s,wrong:r.counts.wrong,ok:r.counts.ok,added:r.counts.added}
      if(k==='base'||k==='transfer'){
        const groups=new Map()
        for(const a of r.trace){
          if(!groups.has(a[0]))groups.set(a[0],[])
          groups.get(a[0]).push(a)
        }
        out[k].episodes=[...groups.values()].map(g=>{
          try{const w=score(g,gt);return [w.n,w.sse]}
          catch(e){if(e.message!=='missing Vicon score')throw e;return [0,0]}
        })
        assert.equal(out[k].episodes.reduce((a,b)=>a+b[0],0),s.n)
      }
    }
    assert.equal(out.base.n,out.transfer.n)
    if(out.longBase)assert.equal(out.longBase.n,out.longTransfer.n)
    console.log(JSON.stringify(out))
  }
}
