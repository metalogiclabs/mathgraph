'use strict'
// Offline adapter to implement a causal choice. Each estimate depends on
// commands through t + 150 ms. It enters the window only after that time.
function monitor(votes,gain){
  let i=0,last=-Infinity,yes=0
  const window=[]
  return time=>{
    if(time<last)throw Error('nonmonotone controls')
    last=time
    while(i<votes.length && votes[i].t+.15<time){
      const {value}=votes[i++]
      const vote=Number(Math.abs(value-gain)<Math.abs(value-1))
      window.push(vote)
      yes+=vote
      if(window.length>20)yes-=window.shift()
    }
    return window.length===20 && yes>10 ? gain : 1
  }
}
module.exports=monitor
