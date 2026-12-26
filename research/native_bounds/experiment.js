const fs=require('node:fs'),cp=require('node:child_process')
const learn=require('./learn')
const {execute,derive,certify,leanFile}=require('./semantics')
const assert=require('node:assert/strict')
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const run=(cmd,args,input)=>cp.execFileSync(cmd,args,{input,encoding:'utf8'})
const dir='out/'
function asm(name,tag,ops){
  return ['.text','.globl '+name+',begin_'+tag+',end_'+tag,
    '.type '+name+',@function',name+':','begin_'+tag+':',
    'movl %edi,%eax',...ops,'ret','end_'+tag+':','.size '+name+',.-'+name].join('\n')
}
function build(id,ops,cc){
  const base=dir+id,exe='./'+base+cc
  const file=base+'.S'
  if(cc==='g++')fs.writeFileSync(file,asm('advance_bit','step',ops[0])+'\n'+
    asm('decision','output',ops[1])+'\n.section .note.GNU-stack,"",@progbits\n')
  run(cc,['-O2','driver.cpp',file,'-o',exe])
  const image=run(exe,['image']).trim().split('\n').map(s=>Array.from(Buffer.from(s,'hex')))
  return {image,exe}
}
function one(id,ops){
  const {image,exe}=build(id,ops,'g++')
  console.log('bytes',id,image.map(x=>Buffer.from(x).toString('hex')).join(' '))
  const raw=derive(image)
  // The learner has no access to the machine rows or generator.
  const batch=run(exe,['12'])
  function ask(x){
    return x.length<=12?Number(batch[parseInt('1'+x,2)-1]):Number(run(exe,[],x+'\n').trim())
  }
  const fit=learn(ask,raw.states.length)
  const link=certify(raw,fit)
  const m=fit.rounds.at(-1)
  const record=JSON.stringify({image,link,bound:fit.B,answers:[...fit.data],rounds:fit.rounds})
  fs.writeFileSync(dir+id+'.json',record)
  fs.appendFileSync(dir+'Cases.lean',leanFile(id,image,m,link)+'\n')
  console.log('sealed',id,hash(record))
}
function score(id){
  const {image,link,bound,answers,rounds}=JSON.parse(fs.readFileSync(dir+id+'.json'))
  const {T,F}=rounds.at(-1)
  const second=build(id,null,'clang++')
  assert.deepEqual(second.image,image)
  const truth=run(second.exe,['16'])
  assert.equal(truth.length,131071)
  const d=new Map(answers)
  let held=0
  const q=[0,0]
  for(let i=1;i<=truth.length;i++){
    if(i>1)q[i]=T[q[i>>1]][i&1]
    assert.equal(F[q[i]],Number(truth[i-1]))
    if(!d.has(i.toString(2).slice(1)))held++
  }
  const long=['0'.repeat(4096),'1'.repeat(4096),'01'.repeat(2048),'1100101'.repeat(585)]
  const test=[...d.keys(),...long]
  const check=run(second.exe,[],test.join('\n')+'\n').trim().split('\n')
  assert.equal(check.length,test.length)
  test.forEach((x,i)=>{
    const b=Number(check[i])
    assert.equal(F[[...x].reduce((s,a)=>T[s][a],0)],b)
    if(d.has(x))assert.equal(d.get(x),b)
  })
  // A changed observation routine must invalidate the original proof.
  const changed=[image[0],[137,248,131,224,0,131,240,Number(!F[0]),195]]
  assert.throws(()=>certify(derive(changed),{status:'CONDITIONAL',rounds}),/output mismatch/)
  return [id,bound,T.length,d.size,rounds.length,held]
}
const plan=JSON.parse(fs.readFileSync(process.argv[2]))
for(const code of [[137,248,195,0],[137,248,131,224,128,195],[137,248],[0,195]])
  assert.throws(()=>execute(code,0,0))
assert.throws(()=>derive([[137,248,131,192,1,195],[137,248,195]]),/budget/)
fs.writeFileSync(dir+'Cases.lean','import Native\nopen Native\nset_option maxRecDepth 8000\nset_option maxHeartbeats 4000000\n')
plan.forEach((ops,id)=>one(id,ops))
const rows=plan.map((_,i)=>score(i))
console.log('id bound learned queries rounds held')
rows.forEach(r=>console.log(...r))
console.log('PASS',rows.length,'queries',rows.reduce((s,r)=>s+r[3],0),'held',rows.reduce((s,r)=>s+r[5],0))
fs.writeFileSync(dir+'rows.json',JSON.stringify(rows))
