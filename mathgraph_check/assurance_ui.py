"""Dependency-free review surface; receipt data is rendered as text only."""

HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MathGraph · Assurance history</title><link rel="stylesheet" href="/style.css"><script src="/app.js" defer></script></head>
<body><main><header><p class="brand">MathGraph</p><h1>Version control for assurance</h1>
<p>See what was checked, what changed, and what remains unresolved.</p></header>
<section class="connection" aria-label="Connect to a project">
<label>Project <input id="project" autocomplete="off" placeholder="my-project"></label>
<label>Assurance branch <input id="branch" value="main" autocomplete="off"></label>
<label>Read credential <input id="token" type="password" autocomplete="off"></label>
<label>Git revision to assess (optional)<input id="revision" placeholder="Full commit identity" autocomplete="off"></label>
<button id="load">Load project</button></section>
<p id="message" role="status" aria-live="polite">Connect with the read credential issued for your project.</p>
<section id="summary" hidden><h2 id="verdict"></h2><p id="purpose"></p><p id="scope"></p><p id="questions"></p>
<h2>Claims</h2><div id="claims"></div><h2>History</h2><div id="timeline"></div>
<h2>Compare assurance versions</h2><label>Before <select id="before"></select></label>
<label>After <select id="after"></select></label><button id="compare">Compare</button><div id="difference"></div>
<details><summary>Comparison evidence</summary><pre id="difference-record"></pre></details>
<details><summary>Export and inspect current record</summary><button id="export">Download history</button><pre id="record"></pre></details>
</section><footer>Results describe recorded observations within declared scope. They do not certify every input or infer an unresolved intention.</footer>
</main></body></html>"""

STYLE = """:root{font:16px/1.5 system-ui,sans-serif;color:#172c35;background:#f5f7f8}body{margin:0}main{max-width:1050px;margin:auto;padding:30px 24px}header{border-bottom:1px solid #cbd5da;margin-bottom:25px}h1{font-size:clamp(1.8rem,4vw,2.8rem);line-height:1.2}.brand{font-weight:750;color:#126655}h2{margin-top:28px}label{display:inline-flex;flex-direction:column;gap:5px;margin:0 15px 15px 0;font-size:.9rem}input,select,button{font:inherit;padding:10px;border:1px solid #adbfc6;border-radius:5px}input{max-width:100%;width:205px}button{background:#145f51;color:white;cursor:pointer}button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #3396d2;outline-offset:2px}article{padding:16px 20px;background:white;border:1px solid #d4dfe3;border-radius:8px;margin:12px 0}article p{margin:5px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:14px;background:#e9eef1;border-radius:5px;font-size:.83rem}.PASS{color:#12613d}.FAIL{color:#a32c2c}.UNKNOWN{color:#865900}.meta,footer{color:#526670;font-size:.9rem}footer{border-top:1px solid #cbd5da;margin-top:35px;padding-top:20px}.connection{display:flex;flex-wrap:wrap;align-items:end}.connection button{margin-bottom:15px}#message{overflow-wrap:anywhere}select{max-width:260px}"""

STYLE += "\nmain{overflow-wrap:anywhere}label{max-width:100%;min-width:0}input,select{box-sizing:border-box;min-width:0}"

SCRIPT = """'use strict';
const el=id=>document.getElementById(id); let events=[];
const line=(tag,value)=>{const n=document.createElement(tag);n.textContent=value;return n;};
function base(){return '/api/v1/projects/'+encodeURIComponent(el('project').value.trim());}
async function read(path){const r=await fetch(path,{headers:{Authorization:'Bearer '+el('token').value},cache:'no-store'});const v=await r.json();if(!r.ok)throw Error(v.error||'Request failed');return v;}
el('load').addEventListener('click',async()=>{el('message').textContent='Loading…';el('summary').hidden=true;
 try{const branch='/branches/'+encodeURIComponent(el('branch').value.trim());const q=el('revision').value.trim();
 const [current,history]=await Promise.all([read(base()+branch+(q?'?revision='+encodeURIComponent(q):'')),read(base()+branch+'/history')]);events=history.events;
 el('verdict').textContent=current.status+' · last recorded assurance';el('verdict').className=current.status;
 el('claims').replaceChildren();el('timeline').replaceChildren();el('before').replaceChildren();el('after').replaceChildren();
 if(current.event){const c=current.event.contract;el('purpose').textContent='Purpose: '+c.purpose;
 el('scope').textContent='Conditions: '+(c.conditions.join('; ')||'No additional conditions recorded')+'. Git: '+current.event.source.commit+(current.event.source.dirty?' (working tree observation)':' (producer-reported clean tree)');
 el('questions').textContent='Unresolved: '+(c.unresolved.join('; ')||'None recorded; this is not a completeness guarantee.');}
 for(const [id,c] of Object.entries(current.claims)){const a=line('article','');const p=line('strong',c.status+' · '+id);p.className=c.status;a.append(p,line('p',c.statement));if(c.gap)a.append(line('p','Gap: '+c.gap));if(c.next_check)a.append(line('p','Next: '+c.next_check));if(c.status==='FAIL'&&'expected' in c.observation)a.append(line('p','Expected '+JSON.stringify(c.observation.expected).slice(0,400)+'; observed '+JSON.stringify(c.observation.observed).slice(0,400)));const d=document.createElement('details');d.append(line('summary','Observation'),line('pre',JSON.stringify(c.observation,null,2)));a.append(d);el('claims').append(a);}
 for(const e of events){const a=line('article','');a.append(line('strong',e.kind+(e.contract_changed?' · adopted requirement version':'')),line('p',e.reason),line('p',new Date(e.at_ns/1e6).toLocaleString()+' · '+e.id.slice(0,12)));el('timeline').append(a);
 for(const id of ['before','after']){const o=line('option',e.id.slice(0,12)+' · '+e.kind);o.value=e.id;el(id).append(o);}}
 if(events.length)el('after').value=events[events.length-1].id;el('record').textContent=JSON.stringify(current,null,2);el('summary').hidden=false;
 el('message').textContent=current.boundary||current.reason;
 }catch(e){el('message').textContent=e.message;}});
el('compare').addEventListener('click',async()=>{try{const q=new URLSearchParams({before:el('before').value,after:el('after').value});const diff=await read(base()+'/compare?'+q);el('difference-record').textContent=JSON.stringify(diff,null,2);el('difference').replaceChildren(line('p',diff.contract_changed?'The adopted requirement version changed.':'The adopted requirement version is unchanged.'));let unchanged=0;
 for(const [id,c] of Object.entries(diff.claims)){if(c.before===c.after&&c.before_status===c.after_status){unchanged++;continue;}const a=line('article','');a.append(line('strong',id+' · '+(c.before_status||'Absent')+' → '+(c.after_status||'Absent')));if(c.before!==c.after){a.append(line('p','Before: '+(c.before||'Absent')),line('p','After: '+(c.after||'Absent')));}else a.append(line('p',c.after));for(const [label,r] of [['Before',c.before_observation],['After',c.after_observation]]){if(r&&'expected' in r)a.append(line('p',label+': expected '+JSON.stringify(r.expected).slice(0,400)+'; observed '+JSON.stringify(r.observed).slice(0,400)));}el('difference').append(a);}if(unchanged)el('difference').append(line('p',unchanged+' claims retain the same statement and observed status.'));if(diff.purpose.before!==diff.purpose.after)el('difference').append(line('p','Purpose changed: '+diff.purpose.before+' → '+diff.purpose.after));
 }catch(e){el('difference').textContent=e.message;}});
el('export').addEventListener('click',()=>{const data=JSON.stringify({schema:1,events},null,2);const u=URL.createObjectURL(new Blob([data],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='mathgraph-assurance-history.json';a.click();URL.revokeObjectURL(u);});
"""
