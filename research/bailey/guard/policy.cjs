'use strict'
const calibrate=require('../field/gain.cjs')

// Partition the original per-interval estimates before consulting a reference.
function decide(gain,votes,mid){
  const cells=Array.from({length:4},()=>({n:0,better:0}))
  for(const {t,angle,value} of votes){
    if(![t,angle,value].every(Number.isFinite)||angle===0)throw Error('invalid vote')
    const cell=cells[(t<mid?0:2)+(angle>0?1:0)]
    cell.n++
    if(Math.abs(value-gain)<Math.abs(value-1))cell.better++
  }
  const cover=cells.every(c=>c.n>=20)
  const majority=cells.every(c=>2*c.better>c.n)
  return {cells,countOnly:votes.length>=80?gain:1,
    guarded:cover&&majority?gain:1}
}

function select(scans,od,split){
  const votes=[]
  const {gain,count}=calibrate(scans,od,false,true,v=>votes.push(v))
  if(count!==votes.length)throw Error('incomplete observation')
  return {gain,count,...decide(gain,votes,(od[0][0]+split)/2)}
}
module.exports={select,decide}
