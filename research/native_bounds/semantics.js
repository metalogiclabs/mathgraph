// Interpret bytes dumped by the linked driver. All immediates are nonnegative.
function execute(code,state,bit){
  if(code[0]!==137||code[1]!==248)throw Error('entry')
  let x=state>>>0
  for(let i=2;i<code.length;){
    const op=code[i++]
    if(op===195&&i===code.length)return x
    const mod=code[i++]
    if(op===1&&mod===240){x=(x+bit)>>>0;continue}
    if(op===49&&mod===240){x=(x^bit)>>>0;continue}
    if(op===209&&mod===232){x=x>>>1;continue}
    const k=code[i++]
    if(!(k>=0&&k<128))throw Error('immediate')
    if(op===107&&mod===192)x=Math.imul(x,k)>>>0
    else if(op===131&&mod===192)x=(x+k)>>>0
    else if(op===131&&mod===224)x=x&k
    else if(op===131&&mod===240)x=(x^k)>>>0
    else if(op===193&&mod===232&&k<32)x=x>>>k
    else throw Error('unsupported '+code.join(','))
  }
  throw Error('no return')
}
function derive([step,out]){
  const states=[0],T=[],F=[]
  for(const x of states){
    if(states.length>64)throw Error('unknown: closure budget')
    F.push(Number(execute(out,x,0)!==0))
    T.push([0,1].map(b=>{
      const y=execute(step,x,b)
      if(!states.includes(y))states.push(y)
      return states.indexOf(y)
    }))
  }
  return {states,T,F}
}
function certify(raw,m){
  if(m.status!=='CONDITIONAL')throw Error(m.status)
  const {states,T,F}=raw, model=m.rounds.at(-1)
  const link=[[0,0]]
  for(const [i,j] of link){
    if(F[i]!==model.F[j])throw Error('output mismatch')
    for(let a=0;a<2;a++){
      const u=T[i][a],v=model.T[j][a]
      if(!link.some(([x,y])=>x===u&&y===v))link.push([u,v])
    }
  }
  if(link.length!==states.length)throw Error('not a function')
  return link.map(([i,j])=>[states[i],j])
}
function leanFile(id,image,model,link){
  const list=x=>'['+x.join(',')+']'
  const pairs=x=>list(x.map(([a,b])=>'('+a+','+b+')'))
  const words=new Map([[0,[]]])
  for(const [x,w] of words)for(const a of [0,1]){
    const y=execute(image[0],x,a)
    if(!words.has(y))words.set(y,w.concat(Boolean(a)))
  }
  const witnesses=link.map(([s])=>'trace p 0 '+list(words.get(s))+' = some '+s)
  return [
    'namespace Case'+id,
    'def p : Image := ⟨'+list(image[0])+','+list(image[1])+'⟩',
    'def m : Model := ⟨'+pairs(model.T)+','+list(model.F.map(Boolean))+'⟩',
    'def r : Link := '+pairs(link),
    'theorem valid : check p m r = true := by decide',
    'theorem ceiling : r.length = '+link.length+' ∧ (r.map Prod.fst).Nodup := by decide',
    'theorem witnesses : '+witnesses.join(' ∧ ')+' := by decide',
    'theorem reach (w : Word) : ∃ s ∈ r.map Prod.fst, trace p 0 w = some s := bounded p m r valid w',
    'theorem allWords (w : Word) : observe p (trace p 0 w) = some (m.out (w.foldl m.go 0)) := universal p m r valid w',
    '#print axioms allWords',
    'end Case'+id
  ].join('\n')
}
module.exports={execute,derive,certify,leanFile}
