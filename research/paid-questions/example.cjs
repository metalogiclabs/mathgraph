const optimize=require('./optimizer.cjs')
function grouping(runs){
  const rows=[]
  for(let b=0;b<=1;b++)for(let c=0;c<=b+1;c++)for(let d=0;d<=Math.max(b,c)+1;d++){
    const x=[0,b,c,d], row=[]
    for(let i=0;i<4;i++)for(let j=i+1;j<4;j++)row.push(+(x[i]===x[j]))
    for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<4;k++)
      if(i!==j&&i!==k&&j!==k)row.push(x[i]===x[j]?(x[j]===x[k]?3:0):x[i]===x[k]?1:x[j]===x[k]?2:4)
    rows.push(row)
  }
  return {rows,target:rows.map((_,i)=>i),base:[0,1,2,3,4,5],sites:Array.from({length:24},(_,i)=>6+i),alphabet:5,price:10,gate:1,runs}
}
const {tree,...result}=optimize(grouping(100000))
console.log(result)
require('node:assert/strict').deepEqual([result.stock,result.live,result.code,result.invention,result.verification],[60,42,11,217500,6553])
