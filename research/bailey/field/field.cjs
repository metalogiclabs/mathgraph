'use strict'
// UTIAS static-feature replay. Units are seconds, metres and radians.
function replay(raw, od, codes, mode, probe, period=120) {
  const wrap=t=>Math.atan2(Math.sin(t),Math.cos(t))
  const R=[.01,(Math.PI/180)**2]
  const index=new Map(codes.filter(([j])=>j>=6).map(([j,c])=>[c,j]))
  const scans=new Map()
  for(const [t,c,r,b] of raw){
    if(!index.has(c)||t<od[0][0]||t>od.at(-1)[0]) continue
    if(!scans.has(t))scans.set(t,[])
    scans.get(t).push([r,b,c])
  }
  let x=[0,0,0],P=x.map(()=>[0,0,0]),tags=[],p=0,t0=od[0][0]
  let trace=[]
  function move(t) {
    while(t0<t){
      while(p+1<od.length&&od[p+1][0]<=t0)p++
      let [,v,w]=od[p],end=Math.min(t,od[p+1]?.[0]??t)
      const dt=end-t0,theta=x[2]+w*dt/2,h=Math.cos(theta),k=Math.sin(theta)
      let dx=v*dt*h,dy=v*dt*k
      x[0]+=dx;x[1]+=dy;x[2]=wrap(x[2]+w*dt)
      for(let j=0;j<x.length;j++){P[0][j]-=dy*P[2][j];P[1][j]+=dx*P[2][j]}
      for(let row of P){row[0]-=dy*row[2];row[1]+=dx*row[2]}
      P[0][0]+=.01*dt*h*h;P[1][1]+=.01*dt*k*k
      P[0][1]+=.01*dt*h*k;P[1][0]+=.01*dt*h*k
      P[2][2]+=dt*(Math.PI/60)**2
      t0=end
    }
  }
  function birth(r,b,c){
    let j=x.length,a=b+x[2],h=Math.cos(a),k=Math.sin(a),dx=h*r,dy=k*r
    for(let row of P)row.push(row[0]-dy*row[2],row[1]+dx*row[2])
    P.push(P[0].map((v,i)=>v-dy*P[2][i]),P[1].map((v,i)=>v+dx*P[2][i]))
    P[j][j]+=R[0]*h*h+R[1]*dy*dy
    P[j+1][j+1]+=R[0]*k*k+R[1]*dx*dx
    let q=R[0]*h*k-R[1]*dx*dy
    P[j][j+1]+=q;P[j+1][j]+=q
    x.push(x[0]+dx,x[1]+dy);tags.push(c)
  }
  function model(c,j){
    const m=3+2*j,dx=x[m]-x[0],dy=x[m+1]-x[1],d=Math.hypot(dx,dy)
    if(!(d>0))throw Error("zero distance")
    let u=dx/d,w=dy/d
    const H=[[-u,-w,0,u,w],[w/d,-u/d,-1,-w/d,u/d]]
    const at=[0,1,2,m,m+1]
    function dot(h,z){return h[0]*z[0]+h[1]*z[1]+h[2]*z[2]+h[3]*z[m]+h[4]*z[m+1]}
    function bilinear(h,g){let v=0;for(let i=0;i<5;i++)v+=h[i]*dot(g,P[at[i]]);return v}
    let A=R[0]+bilinear(H[0],H[0]),B=bilinear(H[0],H[1]),D=R[1]+bilinear(H[1],H[1])
    let det=A*D-B*B
    if(!(det>0&&A>0))throw Error("bad innovation")
    return {j,d,b:wrap(Math.atan2(dy,dx)-x[2]),dot,H,A,B,D,det}
  }
  function gate(models,[r,b]){
    let best=null,outer=Infinity
    for(let g of models){
      let a=r-g.d,f=wrap(b-g.b)
      let n=(a*a*g.D-2*a*f*g.B+f*f*g.A)/g.det
      outer=Math.min(outer,n)
      let score=n+Math.log(g.det)
      if(n<4 && (!best||score<best.score))best={g,score,v:[a,f]}
    }
    return best||{add:outer>25}
  }
  function correct(g,v,delta){
    for(let k=0;k<2;k++){
      let h=g.H[k], ph=P.map(row=>g.dot(h,row)), s=R[k]+g.dot(h,ph)
      if(!(s>0))throw Error("bad projection")
      let gain=(v[k]-g.dot(h,delta))/s
      for(let i=0;i<ph.length;i++){
        delta[i]+=ph[i]*gain
        let f=ph[i]/s
        for(let j=0;j<=i;j++)P[j][i]=P[i][j]-=f*ph[j]
      }
    }
  }
  let counts={rows:0,scans:0,groups:0,floor:0,conflictWrong:0,wrong:0,ok:0,
    lost:0,veto:0,added:0,duplicate:0,dropped:0}
  let start=od[0][0],segment=-1
  for(const [t,scan] of scans){
    let bin=Math.floor((t-start)/period)
    if(bin!==segment){
      segment=bin
      x=[0,0,0];P=x.map(()=>[0,0,0]);tags=[]
      t0=start+period*bin
    }
    move(t)
    const ms=tags.map(model)
    const proposals=scan.map(z=>gate(ms,z))
    if(probe)probe(x,P,scan,proposals,counts.scans)
    if(new Set(scan.map(z=>z[2])).size!==scan.length)throw Error("duplicated barcode")
    counts.rows+=scan.length;counts.scans++
    const delta=x.map(()=>0)
    for(let i=0;i<scan.length;i++){
      const {g,v,add,score}=proposals[i]
      if(!g){if(!add)counts.dropped++;continue}
      const rivals=proposals.filter(q=>q.g===g)
      const first=proposals.indexOf(rivals[0])===i
      const conflict=rivals.length>1
      const reject=mode==='drop'?conflict:
        mode==='best'?rivals.some(q=>q.score<score||q.score===score&&proposals.indexOf(q)<i):
        mode==='bit'?(tags[g.j]&1)!==(scan[i][2]&1):false
      if(!reject)correct(g,v,delta)
      const bad=scan[i][2]!==tags[g.j]
      if(conflict&&first){counts.groups++;counts.floor+=rivals.length-1}
      if(conflict&&bad)counts.conflictWrong++
      counts[reject?(bad?'veto':'lost'):(bad?'wrong':'ok')]++
    }
    x=x.map((q,i)=>q+delta[i]);x[2]=wrap(x[2])
    for(let i=0;i<scan.length;i++)if(proposals[i].add){
      counts.duplicate+=Number(tags.includes(scan[i][2]))
      counts.added++
      birth(...scan[i])
    }
    if(!x.every(Number.isFinite)||counts.floor>counts.conflictWrong)throw Error("audit")
    trace.push([start+period*bin,t,x[0],x[1],x[2]])
  }
  return {counts,trace}
}
function score(trace,gt){
  let idx=0,sse=0,n=0,origin,prev,excluded=0
  const wrap=t=>Math.atan2(Math.sin(t),Math.cos(t))
  function pose(t){
    while(idx+1<gt.length&&gt[idx+1][0]<=t)idx++
    const a=gt[idx],b=gt[idx+1]
    if(!b||a[0]>t||b[0]-a[0]>.25)return null
    const u=(t-a[0])/(b[0]-a[0])
    return [a[1]+u*(b[1]-a[1]),a[2]+u*(b[2]-a[2]),a[3]+u*wrap(b[3]-a[3])]
  }
  for(const [start,t,x,y] of trace){
    if(start!==prev){origin=pose(start);prev=start}
    const v=pose(t)
    if(!v||!origin){excluded++;continue}
    let [a,b,h]=origin,c=Math.cos(h),s=Math.sin(h)
    sse+=(a+c*x-s*y-v[0])**2+(b+s*x+c*y-v[1])**2
    n++
  }
  if(!n||!Number.isFinite(sse))throw Error("missing Vicon score")
  return {n,sse,excluded}
}

module.exports={replay,score}
