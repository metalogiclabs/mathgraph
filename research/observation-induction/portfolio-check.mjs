import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const load=f=>JSON.parse(readFileSync(f+'.json','utf8').replace(/\d{16,}/g,s=>'"'+s+'"'))
const [pilot,curves,caps,density]=load('pilot'),live=load('live')
const [qs,uniform,greedy,full]=load('counter')
const sum=a=>a.reduce((x,y)=>x+y,0)
const each=f=>Array.from({length:5},(_,i)=>f(i))
const used=each(()=>new Set())
const round=n=>{
  const step=1n<<BigInt(n.toString(2).length-53)
  let q=n/step,r=n%step
  if(2n*r>step||(2n*r===step&&q%2n===1n))q++
  return q*step
}
function observe(d,x,u,v){
  if(d===0)return [33,34,35,37,38,39,42,44,45,58,62,63,64,91,93,96,123,124,125].includes(x)
  if(d===1)return !(x<u||x>v)
  if(d===2)return round(x)
  if(d===3)return (x-1)%360<180 && x!==0
  for(let i=2;i<=u;i++)if(u%i===0&&x%i===0)return false
  return true
}
function verify(q,traces){
  each(d=>{
    let item=0,t=0
    for(const row of q[d]){
      const key=row.join(',')
      assert(!used[d].has(key));used[d].add(key)
    }
    for(const [j,z,b] of traces[d]){
      assert(j===item&&z===t)
      const [x,y,u,v]=q[d][j]
      const run=a=>observe(d,d===2?BigInt(a)+BigInt(t):a+t,u,v)
      assert.equal(b,Number(run(x)!==run(y)))
      if(b||z===15){item++;t=0}else t++
    }
    assert.equal(traces[d].length,40)
  })
}
const value=(trace,n)=>trace.slice(0,n).filter(([i,t,b])=>b||t===15).length
function table(arr){return each(d=>Array.from({length:7},(_,k)=>sum(arr.map(a=>value(a[d],10+5*k)))))}
for(const [q,t] of pilot)verify(q,t)
assert.deepEqual(table(pilot.map(x=>x[1])),curves)
assert.equal(live.length,40)
for(let i=0;i<40;i++){
  verify(qs[i],full[i])
  for(const [arm,lim] of [[live,caps],[uniform,each(()=>20)],[greedy,density]]){
    each(d=>assert.deepEqual(arm[i][d],full[i][d].slice(0,lim[d])))
    assert.equal(sum(lim),100)
  }
}
const score=(tab,limits)=>sum(each(d=>tab[d][(limits[d]-10)/5]))
const hold=table(full)
let best=0,hind=0,count=0
function enumerate(a,b){
 if(a.length===5){
   if(!b){best=Math.max(best,score(curves,a));hind=Math.max(hind,score(hold,a));count++}
   return
 }
 for(let k=10;k<=40&&k<=b;k+=5)enumerate([...a,k],b-k)
}
enumerate([],100)
assert.equal(best,score(curves,caps))
console.log('check allocations',count,'optimum',best,'hindsight',hind)
const initial=sum(curves.map(c=>c[6]))
for(const [name,arm] of Object.entries({live,uniform,greedy})){
 const totals=each(d=>sum(arm.map(row=>value(row[d],40))))
 const ties=each(d=>sum(arm.map(row=>row[d].filter(([i,t,b])=>t===15&&!b).length)))
 const paired=arm.map((row,i)=>sum(each(d=>value(row[d],40)-value(uniform[i][d],40))))
 console.log('scores',name,JSON.stringify({initial,totals,ties,blind:sum(totals),all:sum(totals)+initial,wins:paired.filter(x=>x>0).length,losses:paired.filter(x=>x<0).length,paired}))
}
console.log('receipt digest',createHash('sha256').update(JSON.stringify([pilot,caps,density,qs,live,uniform,greedy,full])).digest('hex'))
