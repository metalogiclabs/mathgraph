'use strict'
const assert=require('node:assert/strict')
const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x))
function reference(gt,t){
  let lo=0,hi=gt.length-1
  if(t<gt[lo][0]||t>=gt[hi][0])return null
  while(hi>lo+1){
    const mid=(lo+hi)>>1
    if(gt[mid][0]<=t)lo=mid
    else hi=mid
  }
  const a=gt[lo],b=gt[hi],dt=b[0]-a[0]
  if(dt>.25)return null
  const q=(t-a[0])/dt
  return [a[1]+q*(b[1]-a[1]),a[2]+q*(b[2]-a[2]),a[3]+q*wrap(b[3]-a[3])]
}

// Re-express a single existing trajectory at fixed alternate anchors.
// No filtering, matching, alignment fit or policy selection occurs here.
function sensitivity(trace,gt){
  const start=trace[0][0]
  assert(trace.every(z=>z[0]===start))
  const anchors=[[start,start,0,0,0],...[15,30,60].map(d=>
    trace.find(z=>z[1]>=start+d && reference(gt,z[1])))]
  assert(anchors.every(Boolean))
  const tail=trace.filter(z=>z[1]>=anchors[3][1] && reference(gt,z[1]))
  return anchors.map(([,t,x,y,h])=>{
    const [a,b,theta]=reference(gt,t),c=Math.cos(theta-h),s=Math.sin(theta-h)
    let sse=0
    for(const [,time,u,v] of tail){
      const [i,j]=reference(gt,time)
      sse+=(a+c*(u-x)-s*(v-y)-i)**2+(b+s*(u-x)+c*(v-y)-j)**2
    }
    return {offset:t-start,n:tail.length,rmse:Math.sqrt(sse/tail.length)}
  })
}

function audit(gt,start,od,raw,landmarks,codes){
  const lookup=new Map(codes.map(([j,c])=>[c,j]))
  const points=new Map(landmarks.map(([j,x,y])=>[j,[x,y]]))
  const residuals=[[],[]]
  for(const [t,c,,bearing] of raw){
    const landmark=points.get(lookup.get(c))
    if(t<start||t>=start+120||!landmark)continue
    const p=reference(gt,t)
    if(!p)continue
    const h=Math.atan2(landmark[1]-p[1],landmark[0]-p[0])-bearing
    residuals[Number(t>=start+10)].push(wrap(h-p[2]))
  }
  const bearings=residuals.map(v=>{
    v.sort((a,b)=>a-b)
    return {n:v.length,median:v[v.length>>1]??null,large:v.filter(h=>Math.abs(h)>1).length}
  })
  let peak=null
  for(let k=1;k<gt.length;k++){
    const [t,x,y,h]=gt[k],[u,a,b,g]=gt[k-1]
    if(u<start||t>=start+120||t-u>.05||t<=u)continue
    const jump=Math.hypot(x-a,y-b)
    if(!peak||jump>peak.jump){
      const prior=od.findLast(z=>z[0]<=u)
      peak={time:t,dt:t-u,jump,turn:wrap(h-g),speed:prior[1],yaw:prior[2]}
    }
  }
  return {bearings,peak}
}
module.exports={reference,sensitivity,audit}
