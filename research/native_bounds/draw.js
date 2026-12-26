function draw(seed,n){
 let u=parseInt(seed.slice(0,8),16)
 const pick=a=>{u=(Math.imul(1664525,u)+1013904223)>>>0;return a[Math.floor(u* a.length/4294967296)]}
 const imm=(op,k)=>op+' $'+k+',%eax'
 const add='addl %esi,%eax',xor='xorl %esi,%eax'
 return Array.from({length:n},(_,i)=>{
   const mask=pick([3,7,7]),k=pick([1,2,3,4,5,6,7]),a=pick([add,xor])
   const mul=imm('imull',pick([3,5,7,9]))
   const family=[
     [mul,a,imm('addl',k)],
     [imm('shrl',1),a,mul,imm('xorl',k)],
     [a,imm('xorl',k),mul,imm('addl',k)],
     [imm('imull',2),a,imm('xorl',k)]]
   return [[...family[i%4],imm('andl',mask)],
     [imm('xorl',pick([0,1,2,3])),imm('andl',pick([1,2,3,5,7]))]]
 })
}
console.log(JSON.stringify(draw(process.argv[2],24),null,2))
