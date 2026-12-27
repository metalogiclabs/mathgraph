
const $=s=>document.getElementById(s);
let goal=1,n=4,wide=1;
const c=2*Math.sin(4e-9)**2;
const angle=k=>2e9*Math.asin(Math.sqrt(k*c)/2);
function grid(){
 let rows=[];
 for(let w=1;w<=4;w++)for(let u=1;u<=4;u++)
 for(let n=Math.abs(w-u);n<=w+u;n++) rows.push([w,u,n]);
 return rows;
}
function check([w,u,n]){
 const pair=w<=3 && u<=3, all=w+u+n<=6;
 return {need:goal?all:pair, test:[pair,pair&&n<=2,pair&&n<=3,pair&&all]};
}
function witness(rows){
 const slice=rows.filter(([w,u])=>w===2&&u===2);
 for(let a of slice)for(let b of slice.slice().reverse())
   if(check(a).need&&!check(b).need)return [a,b];
 return null;
}
function search(rows){
 let solutions=[];
 for(let size=0;size<=3;size++){
  for(let mask=0;mask<8;mask++){
   let keys=[1,2,3].filter(i=>mask & (1<<(i-1)));
   if(keys.length!==size)continue;
   if(rows.every(r=>{let {test,need}=check(r);
    return (test[0] && keys.every(i=>test[i]))===need;
   }))solutions.push(keys);
  }
  if(solutions.length)break;
 }
 return solutions;
}
const names=['West + up','North ≤ 2 counts','North ≤ 10 nrad','Total ≤ 6 counts'];
const verdict=b=>b?'<b class=good>Pass</b>':'<b class=bad>Fail</b>';
function draw(){
 $('goal').selectedIndex=goal;
 for(let [id,v] of [['cases',n],['uses',goal],['sets',wide]])for(let b of $(id).children)b.setAttribute('aria-pressed',+b.dataset.i===v);
 $('answer').innerHTML=goal?'<div class="result hold"><b>Hold for review.</b> Both readings pass. Compatible rotations range from 8 to 11.31371 nrad in their worst direction. The two readings alone cannot settle this use.</div>':'<div class=result><b>Pass.</b> Both reported directions are within 10 nrad. The written test answers exactly the question asked.</div>';
 const total=4+n, vals=[2,2,n,total/2];
 $('bars').innerHTML=vals.map((k,i)=>'<div class=line><span>'+['West','Up','North','Worst'][i]+'</span><div class=track><div class="bar '+(k>3?'badbar':'')+'" style="width:'+angle(k)/12*100+'%"></div></div><span>'+angle(k).toFixed(3)+'</span></div>').join('');
 $('out').innerHTML='<p>Written test &nbsp;'+verdict(true)+' &nbsp; · &nbsp; Receiver &nbsp;'+verdict(!goal||total<=6)+'</p>'+(n===3?'All three axis errors fit. The worst direction still exceeds 10 nrad.':n===4?'North moves by the full rotation angle.':'North is the axis of rotation and stays fixed.');
 $('calc').innerHTML='<p>In squared chord counts, W = U = 2 and N = '+n+'. The worst squared error is '+total+'/2 counts. The quaternion vector part (north, west, up) is approximately</p><pre>('+[4-n,n,n].map(i=>Math.sqrt(i*c/8).toExponential(5)).join(', ')+')</pre><p>The positive scalar part is √(1 − '+total+'c/8). The construction below defines c and avoids rounding this value to 1.</p>';
 let rows=wide?grid():[0,4,3,2].map(i=>[2,2,i]),results=rows.map(check);
 const p=witness(rows);
 $('witness').textContent=p?'For west and up at 8 nrad, the search found a pass at north count '+p[0][2]+' and a failure at count '+p[1][2]+'. Both pass the written test.':'No opposite decisions at the two 8 nrad readings for this use.';
 $('table').innerHTML='<table><tr><th>Base test, then add</th><th>Admit</th><th>False accept</th><th>False reject</th></tr>'+names.map((name,i)=>'<tr><td>'+(i?'+ ':'')+name+'</td>'+[r=>r.test[i],r=>r.test[i]&&!r.need,r=>!r.test[i]&&r.need].map(f=>'<td>'+results.filter(f).length+'</td>').join('')+'</tr>').join('')+'</table>';
 $('pick').innerHTML='<strong>Smallest additions for this sample</strong><br>'+search(rows).map(a=>a.map(i=>names[i]).join(' and ')||'None needed').join(' or ')+'. '+(goal?(wide?'The fixed cutoff fails on the larger set.':'Two additions tie. Try all 76 rotations.'):'The base rule already matches this use.');
 let k=$('rule').selectedIndex;
 $('list').innerHTML='<table><tr><th>W</th><th>U</th><th>N</th><th>Test</th><th>Receiver</th></tr>'+rows.map((r,i)=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'<td>'+verdict(results[i].test[k])+'</td><td>'+verdict(results[i].need)+'</td></tr>').join('')+'</table>';
}
$('src').textContent=[grid,check,witness,search].join('\n');
for(let [id,set] of [['uses',x=>goal=x],['sets',x=>wide=x],['cases',x=>n=x]]) for(let b of $(id).children)b.onclick=()=>{set(+b.dataset.i);draw()};
$('goal').onchange=e=>{goal=e.target.selectedIndex;draw()};$('rule').onchange=draw;draw();
