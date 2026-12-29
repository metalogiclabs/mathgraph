import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const load=f=>JSON.parse(readFileSync(f))
const jobs=load('tasks.json'),answers=load('answers.json')
assert.equal(jobs.length,answers.length)
let checked=0, traces=[]
const live=load('live.json'),policy=load('policy.json')
function key(j){return [j.price.length,[4,25,500].filter(u=>u<=j.uses).length,Number(j.rows.length>15)].join('/')+':'}
for(let ix=0;ix<jobs.length;ix++){
  const {kind,rows,setup,price,uses,loss}=jobs[ix], ans=answers[ix]
  let audit=0
  const worlds=rows.map((_,i)=>i)
  const stop=s=>Math.min(...loss[0].map((_,a)=>Math.max(...s.map(i=>loss[i][a]))))
  const parts=(s,q)=>[...new Set(s.map(i=>rows[i][q]))].map(x=>s.filter(i=>rows[i][q]===x))
  const base=stop(worlds)*uses
  let best=Infinity,k=Infinity,fixed=Infinity,seen=new Set()
  // Independent budget feasibility. A question is consumed once per path.
  let memo=new Map()
  function feasible(s,mask,b){
    if(b<0)return false
    const key=[mask,b,...s].join(',')
    if(memo.has(key))return memo.get(key)
    audit++
    let ok=loss[0].some((_,a)=>s.every(i=>loss[i][a]<=b))
    for(let j=0;!ok && j<price.length;j++)if((mask>>j)&1){
      if(price[j]>b)continue
      const cells=parts(s,j)
      ok=cells.length>1 && cells.every(t=>feasible(t,mask^(1<<j),b-price[j]))
    }
    memo.set(key,ok)
    return ok
  }
  let plan=0,levels=[[base,0]]
  let sets=[new Set([worlds.join(',')])]
  for(const [menu,v] of ans.menuValues){
    const mask=menu.reduce((m,j)=>m|(1<<j),0)
    assert(mask>=0&&mask<2**price.length&&!seen.has(mask))
    seen.add(mask)
    assert(feasible(worlds,mask,v)&&!feasible(worlds,mask,v-1))
    checked++
    const fee=menu.reduce((x,j)=>x+setup[j],0)
    const cost=fee+uses*v
    if(cost<best || (cost===best&&menu.length<k)){best=cost;k=menu.length}
    let cells=[worlds]
    for(const j of menu)cells=cells.flatMap(s=>parts(s,j))
    // All reachable world sets equal the cells of all subprojections.
    let all=new Set(cells.map(c=>c.join(',')))
    for(let j of menu)for(let s of sets[mask^(1<<j)])all.add(s)
    sets[mask]=all
    plan+=all.size*(menu.length+1)
    if(menu.length)levels[menu.length]=[best,plan+audit]
    fixed=Math.min(fixed,fee+uses*(menu.reduce((x,j)=>x+price[j],0)+Math.max(...cells.map(stop))))
  }
  assert.equal(seen.size,2**price.length)
  assert.equal(ans.total,best)
  assert.equal(ans.menu.length,k)
  const actual=worlds.map(i=>{
    let node=ans.tree,c=0
    while(node[0]==='ask'){
      const j=node[1]
      assert(ans.menu.includes(j))
      c+=price[j]
      node=node[2].find(([a])=>a===rows[i][j])[1]
    }
    return c+loss[i][node[1]]
  })
  assert.equal(Math.max(...actual),ans.run)
  assert.equal(uses*ans.run+ans.menu.reduce((a,j)=>a+setup[j],0),best)
  assert(best<=fixed&&fixed<=base)

  assert.equal(plan,ans.planUnits)
  let h=key(jobs[ix]),d=0
  while(policy[h]?.[0]){
    d++
    h+=Number(levels[d][0]<levels[d-1][0])
  }
  assert.deepEqual(live[ix],levels.slice(0,d+1))
  traces.push(levels)
}
const train=Number(process.argv[2])
const groups=new Map()
for(let i=0;i<train;i++){
  const h=key(jobs[i])
  if(!groups.has(h))groups.set(h,[])
  groups.get(h).push(i)
}
// Independently reconstruct policy by replacing subtrees from deepest to root.
let nodes=0
for(const [root,ids] of groups){
  const m=jobs[ids[0]].price.length
  let bill=Object.fromEntries(ids.map(i=>[i,traces[i][m][0]]))
  for(let d=m-1;d>=0;d--){
    let bins={}
    for(const i of ids){
      let h=root
      for(let j=1;j<=d;j++)h+=Number(traces[i][j][0]<traces[i][j-1][0])
      ;(bins[h]??=[]).push(i)
    }
    for(const [h,subset] of Object.entries(bins)){
      let gain=0,fee=0
      for(const i of subset){
        gain+=traces[i][d][0]-bill[i]
        fee+=1+traces[i][d+1][1]-traces[i][d][1]
      }
      assert.deepEqual(policy[h],[gain>fee,subset.length,gain,fee])
      nodes++
      for(const i of subset)bill[i]=gain>fee?bill[i]+1+traces[i][d+1][1]-traces[i][d][1]:traces[i][d][0]
    }
  }
}
assert.equal(nodes,Object.keys(policy).length)
console.log('summary verified',checked,nodes,jobs.length)
for(let [name,start,count] of [['train',0,train],['fresh',train,384],['shift',train+384,192]]){
  let s={n:0,base:0,full:0,policy:0,work:0,wins:0,loss:0,skip:0,partial:0,all:0,oracle:0},fixed=[]
  for(let i=start;i<start+count;i++){
    const r=traces[i],p=live[i],d=p.length-1,base=r[0][0],paid=p[d][0]+p[d][1]+p.length
    s.n++;s.base+=base;s.full+=r.at(-1)[0]+r.at(-1)[1];s.policy+=paid
    s.work+=p[d][1]+p.length;s.wins+=+(paid<base);s.loss+=+(paid>base)
    s[d===0?'skip':d===r.length-1?'all':'partial']++
    s.oracle+=Math.min(...r.map(([v,c])=>v+c))
    for(let j=0;j<=6;j++){
      let [v,c]=r[Math.min(r.length-1,j)]
      fixed[j]=(fixed[j]||0)+v+c
    }
  }
  console.log('summary',name,JSON.stringify(s),JSON.stringify(fixed))
}
const bucket={}
for(let i=train;i<jobs.length;i++){
  const j=jobs[i], a=live[i], d=a.length-1, [v,w]=a[d], base=a[0][0]
  const b=bucket[j.uses]??={n:0,funded:0,wins:0,charges:0,saved:0,max:0,sizes:{}}
  b.n++;b.funded+=+(d>0);b.wins+=+(v+w+a.length<base)
  b.charges+=w+a.length;b.saved+=base-v-w-a.length;b.max=Math.max(b.max,w+a.length)
  b.sizes[d]=(b.sizes[d]||0)+1
}
for(const [u,b] of Object.entries(bucket))console.log('reuse',u,JSON.stringify(b))
for(const [h,row] of Object.entries(policy))if(h.endsWith(':'))console.log('gate',h,...row)
console.log('receipt digest',createHash('sha256').update(JSON.stringify([jobs,policy,live,traces])).digest('hex'))
