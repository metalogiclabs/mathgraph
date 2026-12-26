function learn(oracle,B,cap=60000){
 const data=new Map, rounds=[], result=status=>({status,B,data,rounds})
 if(B==null)return result('NO_BOUND')
 function ask(w){
   if(!data.has(w)){
     if(data.size>=cap)throw 'BUDGET'
     let b=Number(oracle(w))
     if(b!==0&&b!==1)throw Error('nonbinary')
     data.set(w,b)
   }
   return data.get(w)
 }
 function *words(h){for(let i=1;i<2**(h+1);i++)yield i.toString(2).slice(1)}
 function run(T,x,i=0){for(let a of x)i=T[i][a];return i}
 function panel(T,F){
   const W=['']
   for(let i=0;i<T.length;i++)for(let j=0;j<i;j++){
     if(W.some(w=>F[run(T,w,i)]!==F[run(T,w,j)]))continue
     let todo=[[i,j,'']],seen=new Set
     for(let [x,y,w] of todo){
       if(F[x]!=F[y]){W.push(w);break}
       if(seen.has(x+','+y))continue
       seen.add(x+','+y)
       for(let a of '01')todo.push([T[x][a],T[y][a],w+a])
     }
   }
   return W
 }
 try{
   const A=[...words(4)], seed=[], S=new Set(['']), E=new Set([''])
   A.forEach(ask)
   function add(x){for(let i=0;i<=x.length;i++)S.add(x.slice(0,i))}
   for(let x of A){
     const tails=seed.map(y=>A.find(z=>x.length+z.length<=4&&ask(x+z)!==ask(y+z)))
     if(tails.includes(undefined))continue
     seed.push(x);add(x)
     for(let z of tails)for(let i=0;i<=z.length;i++)E.add(z.slice(i))
   }
   const cmp=(x,y)=>x.length-y.length||(x<y?-1:x>y?1:0)
   outer:while(true){
     let obs=[...E].sort(cmp),row=x=>obs.map(z=>ask(x+z)).join(''),rep=new Map
     for(let x of [...S].sort(cmp))if(!rep.has(row(x)))rep.set(row(x),x)
     if(rep.size>B)return result('CONTRADICTION')
     for(let x of [...S].sort(cmp)){
       let y=rep.get(row(x))

       for(let a of '01'){
         let r=row(x+a)
         if(!rep.has(r)){S.add(x+a);continue outer}
         if(r!==row(y+a)){
           E.add(a+obs.find(z=>ask(x+a+z)!==ask(y+a+z)));continue outer
         }
       }
     }
     let R=[...rep.values()],T=R.map(x=>[0,1].map(a=>R.indexOf(rep.get(row(x+a))))),F=R.map(ask),W=panel(T,F)
     let rec={R,T,F,W};rounds.push(rec)
     function challenge(){
       for(let [x,b] of data)if(F[run(T,x)]!==b)return x
       for(let u of words(B-R.length+1))for(let x of R)for(let z of W){
         let w=x+u+z
         if(F[run(T,w)]!==ask(w))return w
       }
     }
     let bad=challenge()
     if(bad===undefined)return result('CONDITIONAL')
     rec.counterexample=bad;add(bad)
   }
 }catch(e){if(e==='BUDGET')return result(e);throw e}
}

module.exports=learn
