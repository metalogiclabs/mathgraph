import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const read=f=>JSON.parse(readFileSync(f))
const events=read('events.json'),jobs=read('jobs.json'),{key,host,proof,load,init,logs,digest}=read('trace.json')
const H=createHash('sha256')
const frames=[0,1,2,3].map(j=>{
 const bytes=readFileSync(j+'.npy').subarray(-40960)
 const a=new Int32Array(321*129)
 for(let i=0;i<40960;i++){
   let u=i+322+Math.floor(i/320)
   a[u]=bytes[i]+a[u-1]+a[u-321]-a[u-322]
 }
 return a
})

const sum=a=>a.reduce((x,y)=>x+y,0)
const median=a=>a.slice().sort((a,b)=>a-b)[2]
const [g,b,m,value,skip]=read('policy.json')[key]
const price=[]
// Enumerate all first purchases directly over longevity scenarios.
for(let n=0;n<=128;n++){
 let total=0
 for(let d=1;d<=128;d*=2)
   total+=128/d*(Math.min(n,d)*g+(n<d?b+(d-n)*Math.min(m,g):0))
 price.push(total)
}
assert.equal(Math.min(...price),value)
assert.equal(price.lastIndexOf(value),skip)
assert.equal(logs.length,events.length)
let counts=Array(16).fill(0),winner=Array(16).fill(null)
let actions={compute:0,discover:0,remember:0}
const arms=['generic','whole','rows','v8']
for(let [n,[i,img,alias]] of events.entries()){
 let num=++counts[i]
 let [a,k,samples]=logs[n].v8[2]
 let expect=num<=skip?'compute':num===skip+1?'discover':'remember'
 assert.equal(a,expect)
 actions[a]++
 if(a==='discover'){
   assert.equal(samples.length,3)
   const p=samples.map(median)
   winner[i]=p.indexOf(Math.min(...p))
 }
 assert.equal(k,winner[i]??0)
 assert(img>0&&img<=3)
 assert([0,1].includes(alias))
 for(let arm of arms)assert(logs[n][arm][0]>0&&logs[n][arm][1]>0)
 let rows=jobs[i][2]
 for(let f of [frames[img]]){
   let out=new Int32Array(32*16*256)
   for(let j=0;j<16;j++)for(let [x,y,w,h,c] of rows[j]){
     for(let i=0;i<32;i++){
       let o=(i*16+j)*256, u=(i+y)*321+x,v=u+h*321
       for(let p=0;p<256;p++)out[o+p]+=c*(f[v+p+w]-f[v+p]-f[u+p+w]+f[u+p])
     }
   }
   H.update(Buffer.from(out.buffer))
 }
}

assert.equal(H.digest('hex'),digest)
assert(counts.every(c=>c>0&&c<=128))
console.log('verified',key,skip,events.length,JSON.stringify(actions),JSON.stringify(winner),digest)
let totals=arms.map(k=>host+init[k]+(k==='v8'?load:0)+sum(logs.map(x=>x[k][0]+x[k][1])))
let cold=totals[3]+proof
console.log('stats',key,'ns',...totals,cold,'ratios',totals[0]/cold,totals[0]/totals[3])
for(let [tag,fn] of [['short',c=>c<=4],['medium',c=>c>4&&c<=32],['long',c=>c>32]]){
 let group=logs.filter((_,n)=>fn(counts[events[n][0]]))
 console.log('group',tag,group.length,...arms.map(k=>sum(group.map(x=>x[k][0]+x[k][1]))))
}
console.log('timing',host,proof,load,...arms.flatMap(k=>[init[k],sum(logs.map(x=>x[k][0])),sum(logs.map(x=>x[k][1]))]))
