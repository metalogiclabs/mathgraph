// Optional Node test with minimal DOM stand-ins. No third-party packages.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/../public/pkc.html','utf8');
const ids=Object.fromEntries([...html.matchAll(/\bid="(\w+)"/g)].map(m=>[m[1],{selectedIndex:0}]));
for(const id of ['cases','uses','sets']){
 let block=html.split('id="'+id+'"')[1].split('</button></')[0];
 ids[id].children=Array.from(block.matchAll(/data-i="(\d+)"/g),m=>({dataset:{i:m[1]},setAttribute(){}}));
}
const env={document:{getElementById:k=>ids[k]}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../public/pkc.js','utf8'),env);
function click(id,i){ids[id].children.find(x=>+x.dataset.i===i).onclick()}
for(const [i,v] of [[0,'8.000'],[3,'10.583'],[4,'11.314']]){
 click('cases',i); assert(ids.bars.innerHTML.endsWith(v+'</span></div>'));
}
for(const use of [0,1])for(const wide of [0,1]){
 click('uses',use);click('sets',wide);
 assert.equal(ids.witness.textContent.startsWith('For west'),!!use);
 const data=[...ids.table.innerHTML.matchAll(/<td>(\d+)<\/td>/g)].map(m=>+m[1]);
 if(use&&wide)assert.deepEqual(data,[37,20,0,19,4,2,27,10,0,17,0,0]);
 if(!use)assert.equal(data[1]+data[2],0);
 if(use&&!wide)assert(ids.pick.innerHTML.includes('tie'));
 for(let i=0;i<4;i++){
  ids.rule.selectedIndex=i;ids.rule.onchange();
  assert.equal(ids.list.innerHTML.match(/<tr>/g).length,wide?77:5);
 }
}
ids.goal.onchange({target:{selectedIndex:0}});assert(ids.answer.innerHTML.includes('Pass.'));
console.log('PASS. Page logic and handlers only.');
