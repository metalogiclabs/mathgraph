'use strict'
const fs=require('node:fs'),assert=require('node:assert/strict')
const calibrate=require('./gain.cjs')
const {replay,score}=require('./field.cjs')
function trial(raw,od,codes,fetchTruth){
  const allowed=new Set(codes.filter(([j])=>j>=6).map(r=>r[1]))
  const start=od[0][0],end=Math.min(od.at(-1)[0],raw.at(-1)[0])
  const split=start+120*Math.ceil((end-start)/240)
  const scans=new Map()
  for(const [t,c,r,b] of raw){
    if(!allowed.has(c)||t<start||t>=split)continue
    if(!scans.has(t))scans.set(t,[])
    scans.get(t).push([r,b,c])
  }
  const train=od.filter(([t])=>t<split)
  const hidden=new Map([...scans].map(([t,zs])=>[t,zs.map(([r,b])=>[r,b])]))
  const anonymous=calibrate(hidden,train),tagged=calibrate(scans,train,true)
  const steady=calibrate(hidden,train,false,true)
  const future=raw.filter(([t])=>t>=split)
  const first=od.findIndex(([t])=>t>=split)
  const controls=[[split,...od[first-1].slice(1)],...od.slice(first)]
  let runs={}
  for(const [name,scale,policy] of [
      ['base',1,'base'],['drop',1,'drop'],['anonymous',anonymous.gain,'base'],
      ['combined',anonymous.gain,'drop'],['tagged',tagged.gain,'base'],
      ['steady',steady.gain,'base'],['steadyDrop',steady.gain,'drop']]){
    const adjusted=controls.map(([t,v,w])=>[t,v,w*scale])
    runs[name]=replay(future,adjusted,codes,policy)
  }
  const gt=fetchTruth()
  let out={anonymousGain:anonymous,taggedGain:tagged,steadyGain:steady}
  for(const [k,{counts,trace}] of Object.entries(runs)){
    out[k]={...counts,...score(trace,gt)}
    assert.equal(out[k].n,out.base.n)
    assert.equal(out[k].rows,out.base.rows)
  }
  return out
}
module.exports=trial

if(require.main===module){
  const [root,dataset,robot]=process.argv.slice(2)
  const read=name=>fs.readFileSync(root+'/'+name+'.dat','utf8').trim().split('\n')
    .filter(l=>l.trim()&&!l.trim().startsWith('#')).map(l=>l.trim().split(/\s+/).map(Number))
    .sort((a,b)=>a[0]-b[0])
  const p='Robot'+robot+'_'
  const r=trial(read(p+'Measurement'),read(p+'Odometry'),read('Barcodes'),
    ()=>read(p+'Groundtruth'))
  console.log(JSON.stringify({dataset,robot,...r}))
}
