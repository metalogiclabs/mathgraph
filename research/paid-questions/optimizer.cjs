// Pure finite minimax optimizer. Costs are integer work units.
function optimize({rows,target,base,sites,alphabet,price,gate,runs}) {
  const n=rows.length, full=(1<<n)-1
  if(n>20 || !n || runs<1) throw Error('domain')
  let invention=0, verification=0
  const mask=f=>rows.reduce((m,row,i)=>m|(Number(f(row))<<i),0)
  const goals=target.map((x,i)=>target.reduce((s,y,j)=>s|(Number(x===y)<<j),0))
  function solve(qs,meter){
    const memo=new Map()
    function visit(s){
      if(memo.has(s)) return memo.get(s)
      let best={cost:Infinity}
      if(!(s&~goals[31-Math.clz32(s)])) best={cost:0,answer:target[31-Math.clz32(s)]}
      else for(const [m,c] of qs){
        if(meter) invention++
        const l=s&m, r=s^l
        if(!l||!r)continue
        const yes=visit(l),no=visit(r)
        const cost=c+Math.max(yes.cost,no.cost)
        if(cost<best.cost)best={cost,m,c,yes,no}
      }
      memo.set(s,best)
      return best
    }
    return visit(full)
  }
  const old=base.map(j=>[mask(row=>row[j]),price])
  const stock=solve(old,false)
  let chosen=null
  const candidates=[]
  for(let code=1;code<1<<(alphabet-1);code++){
    // The last pattern is always false. Complementing a question swaps its children.
    const qs=old.slice()
    for(const j of sites){
      invention+=n
      const m=mask(row=>(code>>row[j])&1)
      qs.push([m,price+gate])
    }
    const tree=solve(qs,true)
    for(let i=0;i<n;i++)for(let j=0;j<sites.length;j++){
      verification++
      if(((qs[old.length+j][0]>>i)&1)!==Math.floor(code/2**rows[i][sites[j]])%2)throw Error('table')
    }
    candidates.push([code,tree.cost])
    verify(tree)
    if(!chosen||tree.cost<chosen.tree.cost)chosen={code,tree,qs}
  }
  function verify(t){
    if(t.cost===Infinity)return
    for(let i=0;i<n;i++){
      let u=t,cost=0
      while(u.yes){verification++;cost+=u.c;u=(u.m>>i)&1?u.yes:u.no}
      verification++
      if(u.answer!==target[i]||cost>t.cost)throw Error('certificate')
    }
  }

  const cold=runs*stock.cost, warm=invention+verification+runs*chosen.tree.cost
  return {stock:stock.cost,code:chosen.code,live:chosen.tree.cost,invention,verification,cold,warm,
    best:Math.min(cold,warm),candidates,tree:chosen.tree}
}
module.exports=optimize
