import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const read=f=>JSON.parse(readFileSync(f))
const streams=read('streams.json'),{host,proof,events,digest}=read('trace.json')
const H=createHash('sha256')
const frames=[0,1,2,3].map(j=>{
 const bytes=readFileSync(j+'.npy').subarray(-40960)
 const a=new Int32Array(321*129)
 for(let i=0;i<40960;i++){
   let u=i+321+Math.floor(i/320)
   a[u]=bytes[i]+a[u-1]+a[u-321]-a[u-322]
 }
 return a
})
const seen=new Set(),native=new Set(),whole=new Set(),raws=new Set()
const kinds=['whole','raw','v7','generic']
const add=(s,k)=>{if(s.has(k))return 0;s.add(k);return 1}
const sum=a=>a.reduce((u,v)=>u+v,0)
let pos=0
assert.equal(streams.length,8)
for(let [s,requests] of streams.entries())for(let [model,off,kind,target,rows] of requests){
 const [sid,event,data]=events[pos++]
 assert.equal(sid,s);assert.equal(event,kind)
 // Build dense pixel identities without the compiler's corner representation.
 let keys=rows.map(row=>{
   let pixels=new Int32Array(4096)
   for(let [x,y,w,h,c] of row)
     for(let i=y;i<y+h;i++)for(let j=x;j<x+w;j++)pixels[64*i+j]+=c
   return Buffer.from(pixels.buffer).toString('base64')
 })
 let a=sum(keys.map(k=>add(seen,k))),b=sum(keys.map(k=>add(native,target+':'+k)))
 let wholeMiss=add(whole,target+':'+keys.join(','))
 let rawMiss=sum(rows.map(row=>add(raws,JSON.stringify([target,row]))))
 assert.deepEqual(data.v7[0],[a,b,+(b>0)])
 assert.deepEqual(data.whole[0],[0,wholeMiss,wholeMiss])
 assert.deepEqual(data.raw[0],[0,rawMiss,+(rawMiss>0)])
 if(['repeat','permute','rewrite','revert','restore'].includes(kind))assert.equal(b,0)
 if(kind==='target')assert.equal(a,0)
 for(let k of kinds)assert(data[k][1]>0&&data[k][2].length===4&&data[k][2].every(x=>x>0))
 for(let f of frames){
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
assert.equal(pos,88);assert.equal(events.length,pos);assert.equal(H.digest('hex'),digest)
console.log('verified',pos,seen.size,native.size,raws.size,whole.size,digest)
for(let cat of ['all','original','edits','aliases','contract','repeat']){
 let e=events.filter(([,k])=>cat==='all'||({initial:'original',shift:'original',slide:'original',edit:'edits',coefficient:'edits',permute:'aliases',rewrite:'aliases',target:'contract',restore:'contract',repeat:'repeat',revert:'repeat'})[k]===cat)
 let build=k=>sum(e.map(x=>x[2][k][1])),run=k=>sum(e.map(x=>sum(x[2][k][2])))
 let price=k=>build(k)+run(k)+(cat==='all'?host:0)
 console.log('stats',cat,'seconds',...kinds.map(k=>(price(k)/1e9).toFixed(6)),'coldV7',((price('v7')+(cat==='all'?proof:0))/1e9).toFixed(6))
 if(cat==='all'){
   console.log('timing',host,proof,...kinds.flatMap(k=>[build(k),run(k),sum(e.map(x=>x[2][k][0][2]))]))
 }
}
