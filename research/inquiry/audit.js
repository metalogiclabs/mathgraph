// Independent exhaustive budget search and semantic replay.
const fs=require('fs'),assert=require('assert').strict
const read=p=>fs.readFileSync(p,'utf8').trim()
const rows=p=>read(p).split('\n').map(x=>JSON.parse(x))
const [seed,keys]=JSON.parse(read('key.json')),graphs=rows('graphs'),answers=rows('votes')
assert.equal(keys.length,81);assert.equal(answers.length,81);assert.equal(graphs.length,81)
let stats={}
for(let [idx,k] of keys.entries()){
 let {domain:d,i,obs,act,data,costs,states,names,hidden}=k
 let a=answers[idx],g=graphs[idx],robot=d==='robot',N=obs.length
 assert.equal(a.length,g.length);assert.equal(a.length,states.length)
 if(i<24)for(let w=0;w<N;w++){
   if(d==='math'){
     let [u,v,z]=data[w],f=x=>Math.sign((u*x+v)*x+z)
     assert.deepEqual(obs[w],[-3,-2,-1,0,1,2,3].map(f));assert.deepEqual(act[w],[f(4)])
   }else if(d==='software'){
     let b=data[1].map(x=>Number(new RegExp(data[0][w]).test(x)))
     assert.deepEqual(obs[w],b.slice(0,9));assert.deepEqual(act[w],[2*b[9]+b[10]])
   }else {assert.deepEqual(obs[w],data[w]);assert.deepEqual(act[w],[w])}
 }
 const world=obs.map((_,j)=>j)
 assert.deepEqual(states[0],[world,robot?12:0])
 let ids=new Map(states.map((s,j)=>[JSON.stringify(s),j]))
 assert.equal(ids.size,g.length)
 const scan=(p,q)=>robot?p+[-5,5,-1,1][q]:q
 const legal=(p,q,B)=>{
   if(!robot)return true
   let x=scan(p,q)
   return x>=0&&x<25&&Math.abs(x%5-p%5)+Math.abs(Math.floor(x/5)-Math.floor(p/5))===1&&B.every(w=>obs[w][x]>=0)
 }
 for(let [j,[B,p]] of states.entries()){
   let common=act[B[0]].filter(v=>B.every(w=>act[w].includes(v))).sort((x,y)=>x-y)
   assert.deepEqual(common,g[j][0])
   let qs=costs.map((_,q)=>q).filter(q=>legal(p,q,B))
   assert.deepEqual(names[j],qs);assert.equal(g[j][1].length,qs.length)
   qs.forEach((q,m)=>{
     let x=scan(p,q),children=new Set()
     for(let w of B){
       let C=B.filter(t=>obs[t][x]===obs[w][x])
       children.add(ids.get(JSON.stringify([C,robot?x:0])))
     }
     assert.deepEqual(g[j][1][m],[costs[q],[...children]])
   })
 }
 // Iterate allowed total budget. A full maximum edge cost without
 // change after the initial layer implies permanent stabilization.
 let values=g.map(([ok])=>ok.length?0:Infinity),idle=0
 for(let b=1;idle<Math.max(...costs);b++){
   idle++
   g.forEach(([,qs],j)=>{
     if(values[j]===Infinity&&qs.some(([c,T])=>T.every(t=>values[t]<=b-c))){
       values[j]=b;idle=0
     }
   })
 }
 values.forEach((v,j)=>{
   if(v===Infinity)return assert.equal(a[j],null)
   assert.equal(a[j][0],v)
   if(v===0)return assert(g[j][0].includes(a[j][2]))
   let [c,T]=g[j][1][a[j][1]]
   assert.equal(v,c+Math.max(...T.map(t=>values[t])))
 })
 if(i>=24){assert.equal(values[0],i===24?0:Infinity);continue}
 let s=stats[d]??={finite:0,impossible:0,zero:0,worlds:0,states:0,cost:0,adaptiveWins:0,fixedImpossible:0}
 s.states+=g.length
 if(!isFinite(values[0])){s.impossible++;continue}
 s.finite++;s.cost+=values[0];if(!values[0])s.zero++
 for(let w of [hidden,...world.filter(x=>x!==hidden)]){
   let j=0,paid=0
   while(a[j][0]){
     let m=a[j][1],[c,T]=g[j][1][m]
     paid+=c;assert(paid<=values[0])
     j=T.find(t=>states[t][0].includes(w))
   }
   assert(act[w].includes(a[j][2]));s.worlds++
 }
 // Cheapest nonadaptive common sequence. Only primary cases have singleton actions.
 let pairs=world.flatMap(w=>world.filter(t=>w<t&&act[w][0]!==act[t][0]).map(t=>[w,t]))
 let queue=[[0,states[0][1],pairs]],seen=new Set(),fixed=Infinity
 while(queue.length){
   queue.sort((a,b)=>b[0]-a[0])
   let [v,p,P]=queue.pop(),tag=JSON.stringify([p,P])
   if(seen.has(tag))continue
   seen.add(tag)
   if(!P.length){fixed=v;break}
   costs.forEach((c,q)=>{
     if(!legal(p,q,world))return
     let x=scan(p,q)
     queue.push([v+c,robot?x:0,P.filter(([u,t])=>obs[u][x]===obs[t][x])])
   })
 }
 assert(fixed>=values[0])
 if(fixed>values[0])s.adaptiveWins++
 if(!isFinite(fixed))s.fixedImpossible++
 console.log('CASE',idx,d,i,values[0],fixed)
}
console.log('RESULT',JSON.stringify(stats))
