import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const jobs=JSON.parse(readFileSync('graphs.json')), plans=JSON.parse(readFileSync('plans.json'))
const traces=readFileSync('checks.bin')
const seen=new Set()
let pos=0,outputs=0
for(let j=0;j<100;j++){
  const id=traces[pos++]
  assert(!seen.has(id))
  seen.add(id)
  const [n,rows]=jobs[id], {defs,rows:out}=plans[id]
  assert.equal(out.length,rows.length)
  const inputs=traces.subarray(pos,pos+n*4096)
  pos+=n*4096
  // Independent linear certificate: expand each new definition to a basis vector.
  const basis=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>+(i===j)))
  function expand(row){
    const a=Array(n).fill(0)
    let max=0
    for(let [i,v] of Object.entries(row)){
      for(let k=0;k<n;k++)a[k]+=basis[i][k]*v
      max+=Math.abs(v)*basis[i].reduce((t,x)=>t+Math.abs(x)*255,0)
    }
    assert(max<2147483584)
    return a
  }
  for(const r of defs)basis.push(expand(r))
  for(let k=0;k<rows.length;k++){
    let a=Array(n).fill(0)
    for(let [i,v] of rows[k])a[i]+=v
    assert.deepEqual(a,expand(out[k]))
  }
  for(let t=0;t<4096;t++)for(const row of rows){
    let sum=0
    for(let [i,c] of row)sum+=inputs[t*n+i]*c
    assert.equal(traces[pos++],Math.max(0,Math.min(255,Math.floor((sum+64)/128))))
    outputs++
  }
}
assert.equal(traces.length,pos)
console.log('verified',seen.size,outputs,createHash('sha256').update(traces).digest('hex'))
