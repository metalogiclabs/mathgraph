// Repository-local, opt-in Actions pilot. Only the fixed list-reversal demo is
// supported. Publishing uses the fixed MathGraph App when configured, otherwise Actions.
import {readFile,writeFile,appendFile,mkdtemp,rm} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {openAIModel,reservationCents,parseCommand} from './mention-agent-v1.mjs';
import {repairedSource,dockerRunner,demoPath,originalTarget} from './mention-native-demo-v1.mjs';
import {freshNativeRunner} from './fresh-native-runner-v1.mjs';
import {selectDemoCase} from './mention-demo-cases-v1.mjs';
const repository='metalogiclabs/mathgraph',userId=32909488;
const policy={repositories:[repository],userIds:[userId],handle:'MathGraph',model:'gpt-6.1-sol',inputCentsPerMillion:500,outputCentsPerMillion:2000,maxOutputTokens:4096,maxInputBytes:8000,jobCapCents:25,totalCapCents:25};
const ensure=(ok,code)=>{if(!ok)throw Error(code);};
const appBot='mathgraph-check[bot]',actionsBot='github-actions[bot]';
export function publicationAuth(env={}){
 const readToken=env.GITHUB_TOKEN;ensure(typeof readToken==='string'&&readToken.length>10,'GITHUB_TOKEN_REQUIRED');
 const appToken=env.MATHGRAPH_APP_TOKEN;
 if(appToken){ensure(typeof appToken==='string'&&appToken.length>10&&env.MATHGRAPH_APP_SLUG==='mathgraph-check','APP_IDENTITY_MISMATCH');return {readToken,appToken,botLogin:appBot};}
 ensure(!env.MATHGRAPH_APP_SLUG,'APP_TOKEN_REQUIRED');return {readToken,appToken:null,botLogin:actionsBot};
}
export function publicationToken(auth,method,author){
 if(author!==undefined)ensure([actionsBot,appBot].includes(author),'COMMENT_AUTHOR_REFUSED');
 if(method==='GET'||author===actionsBot)return auth.readToken;
 if(author===appBot)ensure(auth.appToken,'APP_TOKEN_REQUIRED');
 return auth.appToken??auth.readToken;
}
export function paidModelAllowed(history,runId){
 return Array.isArray(history?.workflow_runs)&&history.total_count===history.workflow_runs.length&&history.workflow_runs.some(r=>r.id===runId)&&history.workflow_runs.filter(r=>r.id<=runId).length<=20;
}
export function demoCommand(e,{attempt}={}){
 if(attempt!==1||e?.action!=='created'||e.repository?.full_name!==repository||e.sender?.id!==userId||e.sender.type!=='User'||e.comment?.user?.id!==userId||e.comment.user.type!=='User'||!e.issue?.pull_request||!Number.isSafeInteger(e.issue.number)||e.issue.number<1||!Number.isSafeInteger(e.comment.id)||e.comment.id<1)return null;
 return parseCommand(e.comment.body,'MathGraph');
}
const brandHeader='### <img src="https://raw.githubusercontent.com/metalogiclabs/mathgraph/5a353b197dcc8b4bca66566b5c5b71a226073ce2/website/public/mathgraph-mark-black.png#gh-light-mode-only" width="28" height="28" alt="" /> MathGraph Check';
export function demoProgress({command,sha,runId,stage='prepare',runURL,caseId='list-reversal'}={}){
 const labels={prepare:'Preparing the independent check',check:'Checking the original claim',repair:'Building a candidate repair',verify:'Verifying the repair with Lean',publish:'Opening the verified repair'};
 return ['<!-- mathgraph-progress:'+runId+' -->',brandHeader,'**'+(labels[stage]??labels.check)+'…**','`'+(command==='fix'?'@MathGraph -fix':'@MathGraph -check')+'` · Revision: `'+sha+'`','The result will update here. '+(runURL?'[Follow the run]('+runURL+').':''),caseId==='group-identity'?'Controlled demo · Native group-identity repair':caseId==='artin-generators'?'Published exercise · Controlled assumption test':'Controlled demo · List reversal'].join('\n\n');
}
export function ownsDemoProgress(comment,{sha,runId,botLogin=actionsBot}={}){
 return comment?.user?.login===botLogin&&typeof comment.body==='string'&&comment.body.includes('<!-- mathgraph-progress:'+runId+' -->')&&comment.body.includes('Revision: `'+sha+'`')&&!comment.body.includes('<!-- mathgraph-withdrawn:');
}
export function demoComment({command,sha,native,runURL,repairURL,proposal,repairPerformed=false,botLogin=actionsBot,caseId='list-reversal'}={}){
 if(caseId==='group-identity')return groupComment({command,sha,native,runURL,repairURL,repairPerformed,botLogin});
 const artin=caseId==='artin-generators';
 const lines=[brandHeader,'<!-- mathgraph-source:'+String(sha??'unbound')+' -->'];
 if(command==='check'&&native?.status==='CLAIM_NOT_ESTABLISHED')lines.push('**Proof compiles. The original claim is not established.**',artin?'The proof requires the whole group to commute. The exercise only assumes that the two generators commute.':'The proof assumes the very conclusion it promises to prove.',artin?'| Submitted proof | Original exercise |\n|---|---|\n| Whole group commutes | Only the generators commute |':'| Submitted proof | Original claim |\n|---|---|\n| Compiles in Lean | Not established by this proof |','**Repair it:** comment `@MathGraph -fix`');
 else if(native?.status==='ORIGINAL_TARGET_VERIFIED'){
  lines.push(command==='fix'&&repairPerformed?'**Repair verified against the original claim.**':'**The original claim passes its native check.**');
  if(command==='fix'&&repairPerformed)lines.push(artin?'| Before | After |\n|---|---|\n| Whole group commutes | Only the generators commute |':'| Before | After |\n|---|---|\n| Conclusion assumed | Conclusion proved |');
  lines.push('Lean verified the proof against the original claim.');
 }else lines.push('**Verification is incomplete.**','No verified repair or mathematical conclusion is established.');
 if(repairURL)lines.push('**[Review the repair →]('+repairURL+')** · Draft PR');
 else if(command==='fix'&&repairPerformed&&native?.status==='ORIGINAL_TARGET_VERIFIED')lines.push('The verified patch is available in this run’s artifact. Opening a repair PR was not confirmed.');
 lines.push(artin?'Published exercise · Controlled assumption test':'Controlled demo · List reversal');
 lines.push('<details><summary>Verification receipt</summary>\n\nRevision: ['+String(sha??'unbound').slice(0,10)+'](https://github.com/'+repository+'/commit/'+String(sha??'unbound')+')'+(runURL?' · [Verification run]('+runURL+')':'')+'\n\nLean 4.28.0 · Assumptions: '+(Array.isArray(native?.axioms)?native.axioms.join(', ')||'none':'not audited')+'.\n\nScope: '+(artin?'[Published formal statement](https://github.com/marcusm117/ProofNet-Verified/blob/14879cb23e078d122adecd9578dd26a7304f753b/data/archive/proofnet-verified-4.28/proofnet-1.lean). The stronger assumption was introduced for this demo.':'frozen list-reversal claim only. Model suggestions are advisory.')+'\n\nPublisher: `'+botLogin+'`.\n\n</details>');
 return lines.join('\n\n');
}
function groupComment({command,sha,native,runURL,repairURL,repairPerformed,botLogin}){
 const verified=native?.status==='ORIGINAL_TARGET_VERIFIED';
 const lines=[brandHeader,'<!-- mathgraph-source:'+String(sha??'unbound')+' -->'];
 if(verified){lines.push(repairPerformed?'**Repair verified against the original claim.**':'**The original claim passes its native check.**');if(repairPerformed)lines.push('| Before | After |\n|---|---|\n| Proof fails | Natural powers normalized |');lines.push('Lean verified the unchanged statement.');}
 else if(native?.status==='CLAIM_NOT_ESTABLISHED')lines.push(command==='fix'?'**No verified repair found within this bounded check.**':'**The proof needs repair.**','The submitted proof does not establish the frozen group identity.',...(command==='check'?['**Repair it:** comment `@MathGraph -fix`']:[]));
 else lines.push('**Verification is incomplete.**','No verified repair is established.');
 if(repairURL)lines.push('**[Review the repair →]('+repairURL+')** · Draft PR');
 else if(verified&&repairPerformed)lines.push('The verified patch is in the run artifact. Opening a repair PR was not confirmed.');
 lines.push('Controlled demo · Native group-identity repair');
 lines.push('<details><summary>Verification receipt</summary>\n\nRevision: ['+String(sha).slice(0,10)+'](https://github.com/'+repository+'/commit/'+sha+')'+(runURL?' · [Verification run]('+runURL+')':'')+'\n\nLean 4.28.0 · Assumptions: '+(Array.isArray(native?.axioms)?native.axioms.join(', ')||'none':'not audited')+'.\n\nScope: four frozen group-identity statements. Restricted proof bodies; at most two prequalified native tactic variants. Zero model calls.\n\nPublisher: `'+botLogin+'`.\n\n</details>');
 return lines.join('\n\n');
}
export async function startDemoComment({api,root,number,marker,progressArgs,phase}){
 ensure(['prepare','run','finalize'].includes(phase),'INVALID_PHASE');
 const comments=await api(root+'/issues/'+number+'/comments?per_page=100');ensure(Array.isArray(comments)&&comments.length<100,'COMMENT_WINDOW_INCOMPLETE');
 const existing=comments.find(c=>c.user?.login===(progressArgs.botLogin??actionsBot)&&c.body?.startsWith(marker));
 if(existing&&!ownsDemoProgress(existing,progressArgs))return null;
 if(phase==='finalize'){
  if(existing)await api(root+'/issues/comments/'+existing.id,{method:'PATCH',body:{body:marker+'\n'+demoComment({...progressArgs,native:{status:'UNKNOWN'}})}});
  return null;
 }
 const comment=existing??await api(root+'/issues/'+number+'/comments',{method:'POST',body:{body:marker+'\n'+demoProgress(progressArgs)}});ensure(Number.isSafeInteger(comment.id),'COMMENT_NOT_CREATED');
 return phase==='prepare'?null:comment;
}
export async function createVerifiedRepair({api,root,pr,sha,sourceFile,repaired,event,runURL,sourcePath=demoPath,caseId='list-reversal'}){
 const fresh=async()=>{const live=await api(root+'/pulls/'+event.issue.number);ensure(live.state==='open'&&live.head?.sha===sha,'SOURCE_MOVED');};
 ensure([demoPath,'mathgraph-demo/ArtinGenerators.lean','mathgraph-demo/GroupIdentity.lean'].includes(sourcePath),'UNSUPPORTED_REPAIR_PATH');
 await fresh();
 const branch='mathgraph/repair-'+event.issue.number+'-'+sha.slice(0,10)+'-'+event.comment.id;
 await api(root+'/git/refs',{method:'POST',body:{ref:'refs/heads/'+branch,sha}});
 await api(root+'/contents/'+sourcePath,{method:'PUT',body:{branch,sha:sourceFile.sha,message:caseId==='group-identity'?'fix: normalize natural powers to prove the original group identity':caseId==='artin-generators'?'fix: prove commuting generators under the original Group assumption':'fix: prove list reversal length without assuming the conclusion',content:Buffer.from(repaired).toString('base64')}});
 await fresh();
 const opened=await api(root+'/pulls',{method:'POST',body:{head:branch,base:pr.head.ref,title:caseId==='group-identity'?'Repair the original group identity with Lean-verified tactic normalization':caseId==='artin-generators'?'Prove commuting generators without assuming an abelian ambient group':'Prove the original list-reversal claim without an extra assumption',body:(caseId==='group-identity'?'Applies the frozen native tactic portfolio to the submitted proof, preserving its exact target and assumptions. No model calls or prewritten theorem proof. ':caseId==='artin-generators'?'Reuses the registered subgroup-closure proof constructor under the original Group assumption. The stronger CommGroup assumption was a controlled edit to the published Artin exercise. ':'Removes the conclusion supplied as a hypothesis. ')+'Lean 4.28.0 checked the unchanged original target and its consumer with its declared axiom audit. Controlled demonstration; no general semantic assurance.\n\nNative verification: '+runURL,draft:true}});
 ensure(Number.isSafeInteger(opened.number)&&typeof opened.html_url==='string','REPAIR_PR_NOT_CONFIRMED');
 try{await fresh();}catch(e){const closed=await api(root+'/pulls/'+opened.number,{method:'PATCH',body:{state:'closed'}});ensure(closed.state==='closed','STALE_REPAIR_WITHDRAWAL_UNCONFIRMED');throw e;}
 return {url:opened.html_url,number:opened.number};
}
async function repairProof(apiKey,source){
 ensure(typeof apiKey==='string'&&apiKey.trim(),'OPENAI_API_KEY_REQUIRED');
 const r=await fetch('https://api.openai.com/v1/responses',{method:'POST',redirect:'error',headers:{Authorization:'Bearer '+apiKey,'Content-Type':'application/json'},signal:AbortSignal.timeout(120000),body:JSON.stringify({model:policy.model,store:false,service_tier:'default',max_output_tokens:4096,instructions:'Return a proof body for the ORIGINAL theorem. Do not assume the conclusion or change the statement. Select a supported proof constructor. The native checker, not your answer, determines acceptance.',input:JSON.stringify({original_target:originalTarget,submitted_source:source,supported_proof_constructors:['by simp','by simpa','by exact List.length_reverse']}),text:{format:{type:'json_schema',name:'mathgraph_repair',strict:true,schema:{type:'object',properties:{proof_body:{type:'string',enum:['by simp','by simpa','by exact List.length_reverse']}},required:['proof_body'],additionalProperties:false}}}})});
 ensure(r.ok,'MODEL_REQUEST_FAILED');const d=await r.json();ensure(d.status==='completed'&&Number.isSafeInteger(d.usage?.input_tokens)&&d.usage.input_tokens>=0&&d.usage.input_tokens<=policy.maxInputBytes+8192&&Number.isSafeInteger(d.usage?.output_tokens)&&d.usage.output_tokens>=0&&d.usage.output_tokens<=4096,'MODEL_RESPONSE_INCOMPLETE');
 const texts=(d.output??[]).filter(x=>x.type==='message').flatMap(x=>x.content??[]).filter(x=>x.type==='output_text');ensure(texts.length===1&&texts[0].text.length<1000,'INVALID_REPAIR_OUTPUT');const p=JSON.parse(texts[0].text);ensure(Object.keys(p).length===1,'INVALID_REPAIR_OUTPUT');return repairedSource(p.proof_body);
}
export async function withdrawDemoComments({api,root,number}){
 const live=await api(root+'/pulls/'+number),head=live.head?.sha;
 ensure(/^[a-f0-9]{40}$/.test(head??''),'INVALID_SOURCE');
 const comments=await api(root+'/issues/'+number+'/comments?per_page=100');ensure(Array.isArray(comments)&&comments.length<100,'COMMENT_WINDOW_INCOMPLETE');let count=0;
 for(const c of comments){
  if(![actionsBot,appBot].includes(c.user?.login)||!c.body?.startsWith('<!-- mathgraph-actions-demo-v1:')||c.body.includes('<!-- mathgraph-withdrawn:'))continue;
  const old=c.body.match(/<!-- mathgraph-source:([a-f0-9]{40}) -->/)??c.body.match(/Revision: `([a-f0-9]{40})`/);if(!old||old[1]===head)continue;
  const marker=c.body.split('\n',1)[0];
  const body=marker+'\n<!-- mathgraph-withdrawn:'+head+' -->\n### MathGraph Check\n**Source changed — this result is withdrawn for the current revision.**\n\nRun `@MathGraph -check` again.\n\n<details><summary>Previous bounded result</summary>\n\n'+c.body.slice(marker.length)+'\n\n</details>';
  await api(root+'/issues/comments/'+c.id,{method:'PATCH',author:c.user.login,body:{body}});count++;
 }
 return count;
}
export function withdrawalEvent(eventName,event){
 return eventName==='pull_request'&&event.action==='synchronize'
  &&event.repository?.full_name===repository
  &&event.pull_request?.head?.repo?.full_name===repository
  &&event.pull_request?.base?.repo?.full_name===repository
  &&Number.isSafeInteger(event.number)&&event.number>0;
}
async function main(){
 const event=JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH,'utf8'));const withdrawal=withdrawalEvent(process.env.GITHUB_EVENT_NAME,event);const command=demoCommand(event,{attempt:Number(process.env.GITHUB_RUN_ATTEMPT)});if(!command&&!withdrawal)return;
 ensure(process.env.GITHUB_REPOSITORY===repository&&['issue_comment','pull_request'].includes(process.env.GITHUB_EVENT_NAME),'INVALID_ACTION_CONTEXT');
 ensure(reservationCents(policy)<=25,'BUDGET_CONFIGURATION_INVALID');
 const auth=publicationAuth(process.env),botLogin=auth.botLogin;
 const root='/repos/'+repository;
 const api=async(path,{method='GET',body,author}={})=>{
  ensure(path.startsWith(root+'/'),'API_SCOPE_REFUSED');const r=await fetch('https://api.github.com'+path,{method,redirect:'error',headers:{Authorization:'Bearer '+publicationToken(auth,method,author),Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(20000)});ensure(r.ok,'GITHUB_HTTP_'+r.status);return r.status===204?{}:r.json();
 };
 if(withdrawal){ensure(event.repository?.full_name===repository&&Number.isSafeInteger(event.number)&&event.number>0,'INVALID_WITHDRAWAL_EVENT');const count=await withdrawDemoComments({api,root,number:event.number});console.log(JSON.stringify({withdrawn:count,api_calls:0}));return;}
 const runId=Number(process.env.GITHUB_RUN_ID);ensure(Number.isSafeInteger(runId)&&runId>0,'INVALID_RUN_ID');
 const current=await api(root+'/actions/runs/'+runId);ensure(current.event==='issue_comment'&&current.run_attempt===1,'REPLAYED_ACTION_REFUSED');
 const history=await api(root+'/actions/workflows/'+current.workflow_id+'/runs?event=issue_comment&actor=heathsanchez&per_page=100');const canUseModel=paidModelAllowed(history,runId);
 const authentic=await api(root+'/issues/comments/'+event.comment.id);ensure(authentic.user?.id===userId&&authentic.body===event.comment.body&&authentic.issue_url==='https://api.github.com'+root+'/issues/'+event.issue.number,'COMMENT_IDENTITY_MOVED');
 const pr=await api(root+'/pulls/'+event.issue.number);const sha=pr.head?.sha;ensure(pr.state==='open'&&/^[a-f0-9]{40}$/.test(sha??'')&&pr.head.repo?.full_name===repository&&pr.base.repo?.full_name===repository,'FIRST_PARTY_SOURCE_REQUIRED');
 const sourceCase=selectDemoCase(await api(root+'/pulls/'+event.issue.number+'/files?per_page=100'));
 const sourceFile=await api(root+'/contents/'+sourceCase.path+'?ref='+sha);ensure(sourceFile.encoding==='base64'&&sourceFile.size<=4000,'UNSUPPORTED_DEMO_FILE');const source=Buffer.from(sourceFile.content,'base64').toString('utf8');
 ensure(sourceCase.accepts(source),'UNSUPPORTED_DEMO_SOURCE');
 const phase=process.env.MATHGRAPH_DEMO_PHASE??'run';ensure(['prepare','run','finalize'].includes(phase),'INVALID_PHASE');
 const runURL='https://github.com/'+repository+'/actions/runs/'+runId;
 const marker='<!-- mathgraph-actions-demo-v1:'+event.comment.id+' -->';
 const progressArgs={command,sha,runId,runURL,botLogin,caseId:sourceCase.id};
 if(phase==='prepare'&&process.env.GITHUB_OUTPUT)await appendFile(process.env.GITHUB_OUTPUT,'case='+sourceCase.id+'\n');
 const comment=await startDemoComment({api,root,number:event.issue.number,marker,progressArgs,phase});if(!comment)return;
 const progress=async stage=>{const fresh=await api(root+'/pulls/'+event.issue.number);ensure(fresh.head.sha===sha&&fresh.state==='open','SOURCE_MOVED');await api(root+'/issues/comments/'+comment.id,{method:'PATCH',body:{body:marker+'\n'+demoProgress({...progressArgs,stage})}});};
 const work=await mkdtemp(join(tmpdir(),'mathgraph-native-'));let receipt,repairURL=null,repairNumber=null,proposal=null,modelCalls=0,repairPerformed=false,repairReceipt=null;const repairAttempts=[];
 try{
  let isolatedRun;const nativeRun=sourceCase.isolatedRuns?async(unit,text)=>{if(unit==='Candidate'||!isolatedRun){const directory=await mkdtemp(join(work,'attempt-'));isolatedRun=await freshNativeRunner({directory,dependencyDirectory:process.env.MATHGRAPH_NATIVE_DEPS});}return isolatedRun(unit,text);}:await dockerRunner(work,{dependencyDirectory:sourceCase.needsMathlib?process.env.MATHGRAPH_NATIVE_DEPS:undefined}),trace=[];
  const run=async(unit,source)=>{let r;try{r=await nativeRun(unit,source);}catch(e){trace.push({unit,error:/^[A-Z0-9_]+$/.test(e.message)?e.message:'NATIVE_EXECUTION_INCOMPLETE'});await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-native-trace-'+trace.length+'.json'),JSON.stringify(trace.at(-1)),{mode:0o600,flag:'wx'});throw e;}trace.push({unit,exit_code:r.code,output:r.output.slice(0,12000)});await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-native-trace-'+trace.length+'.json'),JSON.stringify(trace.at(-1),null,2),{mode:0o600,flag:'wx'});return r;};
  const sanity=await run('Sanity','import Std\nexample : 1 + 1 = 2 := by decide\n');const negative=await run('Negative','import Std\nexample : False := by trivial\n');ensure(sanity.code===0&&negative.code===1,'NATIVE_CONTROLS_FAILED');
  ensure(!sourceCase.needsMathlib||process.env.MATHGRAPH_NATIVE_DEPS,'MATHLIB_ENVIRONMENT_REQUIRED');
  await progress('check');
  receipt=await sourceCase.verify({source,run});
  if(command==='fix'&&receipt.status==='CLAIM_NOT_ESTABLISHED'){
   await progress('repair');
   let repaired;if(typeof sourceCase.repair==='function'){const candidate=await sourceCase.repair({source,run,initial:receipt,onAttempt:async item=>{repairAttempts.push(item);await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-native-portfolio-'+repairAttempts.length+'.json'),JSON.stringify(item,null,2),{mode:0o600,flag:'wx'});}});repaired=candidate?.source;repairReceipt=candidate?.receipt;}else repaired=sourceCase.repair??(canUseModel?(modelCalls++,await repairProof(process.env.OPENAI_API_KEY,source)):repairedSource('by simp'));
   if(repaired){ensure(sourceCase.accepts(repaired),'REPAIR_SOURCE_REFUSED');await progress('verify');receipt=await sourceCase.verify({source:repaired,run});ensure(receipt.status==='ORIGINAL_TARGET_VERIFIED','REPAIR_NOT_VERIFIED');repairPerformed=true;
   await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-verified-repair.lean'),repaired,{mode:0o600});
   try{
    await progress('publish');
    const repair=await createVerifiedRepair({api,root,pr,sha,sourceFile,repaired,event,runURL,sourcePath:sourceCase.path,caseId:sourceCase.id});repairURL=repair.url;repairNumber=repair.number;
   }catch(e){if(e.message==='SOURCE_MOVED'||e.message==='STALE_REPAIR_WITHDRAWAL_UNCONFIRMED')throw e;repairURL=null;}
   }
  }else if(command==='check'&&!sourceCase.nativeOnly){
   const snapshot={repository,number:event.issue.number,sha,files:[{filename:sourceCase.path,patch:source.split('\n').map(l=>'+'+l).join('\n')}],runs:[],files_visibility:'COMPLETE',ci_visibility:'COMPLETE'};
   if(canUseModel){modelCalls++;proposal=await openAIModel({apiKey:process.env.OPENAI_API_KEY,policy})({snapshot,analysis:{native_demo:receipt}});}else proposal={status:'NATIVE_ONLY',reason:'PILOT_MODEL_BUDGET_CLOSED'};
  }
  const fresh=await api(root+'/pulls/'+event.issue.number);ensure(fresh.head.sha===sha&&fresh.state==='open','SOURCE_MOVED');
  await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-native-receipt.json'),JSON.stringify({schema:sourceCase.id==='group-identity'?'mathgraph.native-group-demo.v1':sourceCase.id==='artin-generators'?'mathgraph.native-artin-demo.v1':'mathgraph.native-list-demo.v1',case_id:sourceCase.id,command,repository,pr:event.issue.number,source_head:sha,run_id:runId,publisher:{bot_login:botLogin,app_id:botLogin===appBot?5308912:null},lean:'4.28.0',...receipt,api_calls:modelCalls,bounded_repair:repairReceipt,repair_pr:repairURL,repair_method:repairPerformed?(typeof sourceCase.repair==='function'?'FROZEN_NATIVE_TACTIC_PORTFOLIO':sourceCase.repair||!canUseModel?'REGISTERED_CONSTRUCTOR':'MODEL_SELECTED_CONSTRUCTOR'):null,model_assessment:proposal},null,2),{mode:0o600});
  await api(root+'/issues/comments/'+comment.id,{method:'PATCH',body:{body:marker+'\n'+demoComment({command,sha,native:receipt,runURL,repairURL,proposal,repairPerformed,botLogin,caseId:sourceCase.id})}});
  console.log(JSON.stringify({status:receipt.status,command,source_head:sha,run_id:runId,repair_pr:repairURL,api_calls:modelCalls,scope:sourceCase.id==='group-identity'?'FOUR_FROZEN_GROUP_IDENTITIES':sourceCase.id==='artin-generators'?'FIXED_PUBLISHED_ARTIN_FORMAL_TARGET':'FIXED_LIST_REVERSAL_DEMO_ONLY'}));
 }catch(e){await writeFile(join(process.env.RUNNER_TEMP,'mathgraph-native-incomplete.json'),JSON.stringify({status:'UNKNOWN',source_head:sha,case_id:sourceCase.id,run_id:runId,api_calls:modelCalls,bounded_repair:repairReceipt,completed_attempts:repairAttempts,error:/^[A-Z0-9_]+$/.test(e.message)?e.message:'NATIVE_EXECUTION_INCOMPLETE'},null,2),{mode:0o600});if(repairNumber){const closed=await api(root+'/pulls/'+repairNumber,{method:'PATCH',body:{state:'closed'}});ensure(closed.state==='closed','STALE_REPAIR_WITHDRAWAL_UNCONFIRMED');}
 await api(root+'/issues/comments/'+comment.id,{method:'PATCH',body:{body:marker+'\n### MathGraph Check\n**Verification is incomplete.**\n\nNo result is promoted. [Inspect this run]('+runURL+').'}});throw e;}
 finally{await rm(work,{recursive:true,force:true});}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){try{await main();}catch(e){console.error(/^[-A-Z0-9_]+$/.test(e.message)?e.message:'DEMO_CHECK_INCOMPLETE');process.exitCode=1;}}
