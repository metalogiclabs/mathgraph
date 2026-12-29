'use strict'
function median(a){
  a=a.slice().sort((a,b)=>a-b)
  return (a[(a.length-1)>>1]+a[a.length>>1])/2
}
// Use only estimates from a single constant forward and turn command.
// Reject intervals straddling changes instead of attributing them to one mode.
function fit(votes,od){
  let i=0
  const moving=[],spin=[]
  for(const {t,from,value} of votes){
    while(i+1<od.length&&od[i+1][0]<=from)i++
    const [,v,w]=od[i]
    if(!w||v<0)continue
    let stable=true
    for(let k=i+1;k<od.length&&od[k][0]<=t;k++){
      if(od[k][1]!==v||od[k][2]!==w){stable=false;break}
    }
    if(stable)(v===0?spin:moving).push({v,w:Math.abs(w),value})
  }
  const summarize=a=>a.length?{n:a.length,gain:median(a.map(x=>x.value))}:{n:0,gain:1}
  const out={moving:summarize(moving),spin:summarize(spin)}
  const g=out.moving.gain
  if(moving.length<80||!(g>=.25&&g<=1.75))return out
  out.rate=median(moving.map(x=>x.w*x.value))
  out.curvature=median(moving.map(x=>x.w*x.value/x.v))
  out.support=[Math.min(...moving.map(x=>x.v)),Math.max(...moving.map(x=>x.v)),
               Math.min(...moving.map(x=>x.w)),Math.max(...moving.map(x=>x.w))]
  return out
}
function adjust(model,v,w,kind){
  if(!model.support||v<=0||!w)return w
  const [vl,vh,wl,wh]=model.support
  if(v<vl||v>vh||Math.abs(w)<wl||Math.abs(w)>wh)return w
  if(kind==='gain')return w*model.moving.gain
  const rate=kind==='rate'?model.rate:model.curvature*v
  const multiplier=rate/Math.abs(w)
  return multiplier>=.25&&multiplier<=1.75?Math.sign(w)*rate:w
}
module.exports={fit,adjust}

// In a level pinhole model the inverse image height gives forward depth.
// Adjacent singleton observations let us compare radial-change residuals.
// A correspondence is only a hypothesis. No class ID is used here.
function projection(scans,od){
  let previous,p=0,n=0,wins=0
  for(const [t,z] of scans){
    const old=previous
    previous=[t,z]
    if(!old||old[1].length!==1||z.length!==1||t-old[0]>.65)continue
    const [[r,b]]=old[1],[[a,f]]=z
    const h=Math.cos(b),k=Math.cos(f)
    if(Math.abs(k-h)<.03||Math.min(h,k)<.5)continue
    let s=old[0],distance=0
    while(s<t){
      while(p+1<od.length&&od[p+1][0]<=s)p++
      let end=Math.min(t,od[p+1]?.[0]??t)
      distance+=od[p][1]*(end-s)
      s=end
    }
    const shift=distance*(h+k)/2
    const raw=Math.abs(a-r+shift),depth=Math.abs(a/k-r/h+shift)
    if(Math.min(raw,depth)>.15)continue
    n++
    if(depth<raw)wins++
  }
  return {n,wins,use:n>=20 && 3*wins>=2*n}
}
module.exports.projection=projection
