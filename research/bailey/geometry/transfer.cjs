'use strict'
const {adjust}=require('./model.cjs')
function median(a){
  a=a.slice().sort((u,v)=>u-v)
  return (a[(a.length-1)>>1]+a[a.length>>1])/2
}
function transfer(fits,target){
  const donors=fits.filter(f=>f.robot!==target&&f.support&&f.use)
  if(new Set(donors.map(f=>f.robot)).size!==donors.length)throw Error('duplicate donor')
  const enabled=donors.length>=2
  return {
    donors:donors.map(d=>d.robot),enabled,
    turn(v,w){
      if(!enabled||v<=0||w===0)return w
      const rates=donors.filter(({support:[a,b,c,d]})=>v>=a&&v<=b&&Math.abs(w)>=c&&Math.abs(w)<=d)
        .map(d=>adjust(d,v,w,'rate'))
      return rates.length>=2?median(rates):w
    }
  }
}
module.exports=transfer
