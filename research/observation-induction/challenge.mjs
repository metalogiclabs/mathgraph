import {randomBytes,createHash} from 'node:crypto'
import {writeFileSync} from 'node:fs'
const seed=process.argv[2]||randomBytes(16).toString('hex')
console.log('seed',seed)
let counter=0
const rand=n=>createHash('sha256').update(seed+'-'+counter++).digest().readUInt32BE()%n
const list=(n,f)=>Array.from({length:n},(_,i)=>f(i))
const uniform=(n,m=1)=>list(n,()=>m)
function exact(kind,rows,labels,setup,price,uses,penalty){
  return {kind,rows,setup,price,uses,loss:labels.map(y=>list(Math.max(...labels)+1,a=>a===y?0:penalty))}
}
const jobs=[]
for(const uses of [1,2,20]){
  jobs.push(exact('categories',list(6,i=>[i>>1,...list(3,j=>Number((i>>1)===j && i%2===1))]),list(6,i=>i),[6,2,2,2],[1,1,1,1],uses,10))
  jobs.push(exact('xor',[[0,0],[0,1],[1,0],[1,1]],[0,1,1,0],[3,3],[1,1],uses,6))
}
// Balanced first question competes with a question that routes directly to a solution.
jobs.push(exact('routing',list(8,i=>[i%2,i<6?0:i-5]),[0,0,0,0,0,0,1,2],[0,0],[1,1],20,12))
for(const kind of ['parity','route','repeated','fallback'])for(let z=0;z<48;z++){
  let m=4+rand(3),n=6+rand(8),uses=[1,4,25,500][z%4]
  let setup=list(m,()=>rand(24)),price=list(m,()=>1+rand(8))
  let arity=list(m,()=>2+rand(3))
  let rows=list(n,()=>arity.map(a=>rand(a)))
  let j
  if(kind==='parity'){
    rows=list(2**m,i=>list(m,a=>(i>>a)&1))
    let pick=list(m,i=>i).map(i=>[rand(99999),i]).sort((a,b)=>a[0]-b[0]).slice(0,2+rand(m-1)).map(x=>x[1])
    j=exact(kind,rows,rows.map(x=>pick.reduce((a,i)=>a^x[i],0)),setup,price,uses,8+rand(38))
  }else if(kind==='route'){
    j=exact(kind,rows,rows.map(x=>x[1+x[0]%(m-1)]),setup,price,uses,8+rand(38))
  }else if(kind==='repeated'){
    j=exact(kind,rows,list(n,i=>i),setup,price,uses,8+rand(38))
  }else{
    let actions=3+rand(4)
    j={kind,rows,setup,price,uses,loss:list(n,()=>list(actions,()=>rand(40)))}
  }
  jobs.push(j)
}
writeFileSync('tasks.json',JSON.stringify(jobs))
