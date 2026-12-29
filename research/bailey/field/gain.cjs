'use strict'
// Adjacent static-feature scans. Estimate yaw scale without position truth.
// d(bearing)/dt = v sin(bearing)/range - yaw_rate for a stationary point.
function calibrate(scans,od,tagged=false,steady=false,observe){
  let votes=[],p=0,last=null
  for(const [t,zs] of scans) {
    if(last){
      const [start,prev]=last
      let dt=t-start,s=start,angle=0,distance=0
      if(dt>0 && dt<=.65){
        while(s<t){
          while(p+1<od.length&&od[p+1][0]<=s)p++
          const end=Math.min(t,od[p+1]?.[0]??t)
          angle+=(end-s)*od[p][2]
          distance+=(end-s)*od[p][1]
          s=end
        }
        let stable=true
        if(steady){
          let q=p
          while(q>0&&od[q][0]>start-.15)q--
          if(od[q][0]>start-.15||od.at(-1)[0]<t+.15)stable=false
          for(;q<od.length&&od[q][0]<=t+.15;q++){
            if(Math.abs(od[q][2]-angle/dt)>.10*Math.abs(angle/dt))stable=false
          }
        }
        if(stable&&Math.abs(angle)>=.10){
          const local=[]
          for(const [r,b,id] of prev){
            if(!(r>.5))continue
            const hits=zs.filter(([a,f,c])=>tagged?c===id:
              Math.abs(a-r+distance*Math.cos(b))<.15)
            if(hits.length!==1)continue
            const [a,f]=hits[0]
            if(!(a>.5))continue
            const shift=.5*distance*(Math.sin(b)/r+Math.sin(f)/a)
            const value=(b-f+shift)/angle
            if(Number.isFinite(value))local.push(value)
          }
          if(local.length){
            const value=median(local)
            votes.push(value)
            if(observe)observe({t,angle,value,from:start})
          }
        }
      }
    }
    last=[t,zs]
  }
  // Keep the original command if evidence is scarce or outside model bounds.
  let estimate=median(votes)
  const enough=votes.length>=20 && estimate>=.25 && estimate<=1.75
  return {gain:enough?estimate:1,count:votes.length}
}
function median(values){
  if(!values.length)return null
  const a=values.slice().sort((x,y)=>x-y)
  return (a[Math.floor((a.length-1)/2)]+a[Math.floor(a.length/2)])/2
}
module.exports=calibrate
