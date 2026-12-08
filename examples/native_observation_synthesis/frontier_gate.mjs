// Causal developmental frontier: structural admission evaluator, not an oracle.
// Run: node frontier_gate.mjs --selftest OR node frontier_gate.mjs receipt.json
// Parent: 0578b42e480e05835d855da6e8f292bf90a52213
// All test fixtures are synthetic; no holdout is opened by this module.
import {readFileSync} from "node:fs";
function assess(c) {
  try { return assessShape(c); } catch (_) { return {g2g3:"UNKNOWN",g4:"UNKNOWN",reason:"MALFORMED_RECEIPT"}; }
}
function assessShape(c, prefix = false) {
  const fail = (reason) => ({g2g3:"UNKNOWN",g4:"UNKNOWN",reason});
  const sha = x => typeof x==="string" && /^[0-9a-f]{64}$/.test(x);
  const names=["retained","ledger","ablation"];
  const metrics=["model_tokens","tool_calls","native_calls","cpu_ms","wall_ms","human_ms","storage_byte_ms"];
  const metered = x => x && metrics.every(k=>Number.isSafeInteger(x[k]) && x[k]>=0);
  const within = (x,y)=>metered(x)&&metered(y)&&metrics.every(k=>x[k]<=y[k]);
  const total = xs => Object.fromEntries(metrics.map(k=>[k,xs.reduce((s,x)=>s+x[k],0)]));
  const set = a => new Set(a);
  const sup = (a,b)=>[...b].every(x=>a.has(x));
  const receipt = x=>sha(x);
  if (!c || c.schema!==1 || !receipt(c.registration) || !receipt(c.independent_audit) ||
      !receipt(c.common_history) || !receipt(c.initial_repertoire) ||
      c.registration_precedes_reveal!==true || c.no_prior_exposure!==true ||
      c.independent_registrar!==true || c.owner_judges_frozen!==true ||
      c.comparator_unrestricted!==true || c.same_tools_and_information!==true ||
      c.ablation_reconstruction_allowed!==true || c.full_cost_metered!==true ||
      c.no_cross_arm_leakage!==true || !metered(c.campaign_cap))
    return fail("REGISTRATION_OR_FAIRNESS_UNVERIFIED");
  const registered = prefix ? c.registered_tasks : c.stages;
  if (!Array.isArray(c.stages)||c.stages.length>3 || (!prefix && c.stages.length!==3) ||
      !Array.isArray(registered)||registered.length!==3 ||
      new Set(registered.map(s=>s.task)).size!==3 ||
      new Set(registered.map(s=>s.family)).size!==3 ||
      new Set(registered.map(s=>s.owner)).size<2)
    return fail("THREE_DISTINCT_REGISTERED_STAGES_REQUIRED");
  if(prefix) {
    const ids=["task","family","owner"], pins=["task_pin","judge_pin","task_registration",
      "source_pin","protected_tests_pin","contract_pin","owner_authority_receipt"];
    if(!receipt(c.registration_review)||!receipt(c.comparator_pin)||
       !receipt(c.permitted_tools_pin)||!receipt(c.permitted_information_pin) ||
       !registered.every(t=>ids.every(k=>typeof t[k]==="string"&&t[k].trim().length>0) &&
         pins.every(k=>receipt(t[k]))&&metered(t.cap)))
      return fail("OPAQUE_MANIFEST_INCOMPLETE");
    if(new Set(registered.map(t=>t.task_pin)).size!==3 ||
       new Set(registered.map(t=>t.task_registration)).size!==3)
      return fail("TASK_COMMITMENT_REUSED");
    for(const [i,s] of c.stages.entries()) {
      const t=registered[i];
      if(![...ids,...pins].every(k=>s[k]===t[k]) ||
         !metered(s.cap)||!metrics.every(k=>s.cap[k]===t.cap[k]))
        return fail("STAGE_DIFFERS_FROM_FROZEN_MANIFEST_"+i);
      if(!receipt(s.admission_receipt)||s.admission_independently_accepted!==true ||
         s.previous_admission!==(i===0?c.registration_review:c.stages[i-1].admission_receipt))
        return fail("INDEPENDENT_ADMISSION_CHAIN_MISSING_"+i);
    }
    const links=[c.registration_review,...c.stages.flatMap(s=>[s.release_receipt,s.admission_receipt])];
    if(new Set(links).size!==links.length) return fail("REUSED_RELEASE_OR_ADMISSION_RECEIPT");
  }
  const seen = new Set();
  const wins=[];
  const strict=[];
  const edges=[];
  const capabilities=new Set();
  for (const [i,s] of c.stages.entries()) {
    if(prefix && i>0 && !strict[i-1]) return fail("LATER_TASK_AFTER_FAILED_STRICT_ACQUISITION");
    if (!s.task||!s.family||!s.owner||!receipt(s.task_pin)||!receipt(s.judge_pin)||
        !receipt(s.task_registration)||!receipt(s.release_receipt)||
        s.no_substitution!==true||s.opened_in_order!==true||!metered(s.cap))
      return fail("TASK_IDENTITY_OR_REVEAL_UNVERIFIED");
    for (const name of names) {
      const a=s.arms?.[name];
      if (!a||!receipt(a.run)||!receipt(a.independent_native_review)||
          !receipt(a.input_history)||!receipt(a.cost_ledger)||
          a.complete!==true||typeof a.protected_ok!=="boolean"||a.unknown_count!==0||
          !within(a.cost,s.cap)||!Array.isArray(a.findings)||
          new Set(a.findings).size!==a.findings.length||
          !a.findings.every(x=>typeof x==="string"&&x.length>0)||
          a.canonical_novel_findings_verified!==true)
        return fail("ARM_INCOMPLETE_OR_INVALID_"+i+"_"+name);
    }
    const r=s.arms.retained,l=s.arms.ledger,a=s.arms.ablation;
    if (names.some(n=>s.arms[n].protected_ok===false))
      return {g2g3:"UNKNOWN",g4:r.protected_ok===false?"REJECTED_PROTECTED_REGRESSION":"UNKNOWN",reason:"PROTECTED_CONTROL_FAILURE_"+i};
    if (!receipt(r.acquired_capability)||capabilities.has(r.acquired_capability)||
        !receipt(r.capability_novelty_review)||!receipt(r.capability_warrant)||
        !receipt(r.native_acquisition_review)||!r.findings.includes(r.acquired_finding_id))
      return fail("NEW_WARRANTED_CAPABILITY_WITNESS_REQUIRED_"+i);
    capabilities.add(r.acquired_capability);
    if (new Set(names.map(n=>s.arms[n].input_history)).size!==1 ||
        (i===0 && r.input_history!==c.common_history))
      return fail("HISTORY_INFORMATION_MISMATCH");
    // The ledger and ablation see all past raw evidence, including discoveries.
    // Only the retained arm starts with the selected executable preloaded.
    if (i>0) {
      if (!receipt(s.selected_predecessor)||s.selected_predecessor!==c.stages[i-1].arms.retained.acquired_capability||
          !receipt(s.physical_withdrawal)||!receipt(s.restoration)||
          s.withdrawal_scope_only_predecessor!==true||!receipt(s.predecessor_use_trace)||
          s.restoration_reproduces_retained!==true)
        return fail("CAUSAL_INTERVENTION_UNVERIFIED");
    }
    const all=new Set(names.flatMap(n=>s.arms[n].findings));
    if ([...all].some(x=>seen.has(x))) return fail("REPEATED_DISCOVERY_NOT_NOVEL");
    for(const x of all) seen.add(x);
    const R=set(r.findings),L=set(l.findings),A=set(a.findings);
    if (i>0) wins.push(sup(R,L)&&sup(R,A)&&R.size>L.size&&R.size>A.size&&
      !L.has(r.acquired_finding_id)&&!A.has(r.acquired_finding_id));
    const v=s.strict_acquisition;
    strict.push(!!v&&receipt(v.old_language_obstruction)&&receipt(v.machine_emitted_code)&&
      receipt(v.independent_warrant)&&receipt(v.native_fail_repair_pass)&&
      receipt(v.protected_replay)&&v.no_investigator_supplied_new_kind===true&&
      v.machine_selected_continuation===true&&receipt(r.acquired_capability)&&
      r.acquired_capability===v.machine_emitted_code&&
      (i===0||v.unchanged_predecessor_transfer===true));
    if (i>0) edges.push({stage:s.task, discovery:"recorded_by_intervention",warrant:v?.independent_warrant??null,
      execution:s.execution_dependencies??null});
  }
  for (const name of names) if(!within(total(c.stages.map(s=>s.arms[name].cost)),c.campaign_cap))
    return fail("CUMULATIVE_BUDGET_EXCEEDED_"+name);
  if(prefix) {
    if(strict.some(x=>!x)) return fail("STRICT_ACQUISITION_NOT_ADMITTED");
    if(c.stages.length<3) return {g2g3:"UNKNOWN",g4:"UNKNOWN",
      reason:"PREFIX_STRUCTURALLY_ELIGIBLE",next_task:registered[c.stages.length].task,
      retained_wins:wins,strict_acquisition_gates:strict};
  }
  const g4=wins.every(Boolean);
  return {g2g3:strict.every(Boolean)?"ELIGIBLE_FOR_INDEPENDENT_REVIEW":"UNKNOWN",
    g4:g4?"ELIGIBLE_FOR_INDEPENDENT_REVIEW":"NOT_DEMONSTRATED",
    retained_wins:wins,strict_acquisition_gates:strict,edges,
    reason:g4?"TWO_LATER_STRICT_DISCOVERY_GAINS":"NO_TWO_STAGE_CAUSAL_COMPARATIVE_GAIN",
    boundary:"Structural receipt gate only. Does not authenticate signers, byte hashes, independence, novelty, costs, native replay or proof. Never promotes to WARRANTED."};
}
// Does not release or decrypt anything. An external registrar must authenticate the
// manifest, receipts, chronology, ownership, signatures, budget and actual bytes.
function assessRelease(c) {
  try {
    const r=assessShape(c,true);
    const release=r.reason==="PREFIX_STRUCTURALLY_ELIGIBLE"
      ?"ELIGIBLE_TO_REQUEST_INDEPENDENT_RELEASE"
      :r.g2g3==="ELIGIBLE_FOR_INDEPENDENT_REVIEW"?"CAMPAIGN_COMPLETE":"WITHHOLD";
    return {...r,release,boundary:"Structural prefix check only; registrar authentication and actual release remain external."};
  } catch (_) {return {release:"WITHHOLD",g2g3:"UNKNOWN",g4:"UNKNOWN",reason:"MALFORMED_RECEIPT"};}
}
function syntheticFixture(){
  const hash = n=>n.toString(16).padStart(64,"0");
  const cost=Object.fromEntries(["model_tokens","tool_calls","native_calls","cpu_ms","wall_ms","human_ms","storage_byte_ms"].map(k=>[k,1]));
  const cap=Object.fromEntries(Object.keys(cost).map(k=>[k,3]));
  const fixture=()=>({schema:1,registration:hash(1),independent_audit:hash(2),common_history:hash(3),
    initial_repertoire:hash(4),registration_precedes_reveal:true,no_prior_exposure:true,
    independent_registrar:true,owner_judges_frozen:true,comparator_unrestricted:true,
    same_tools_and_information:true,ablation_reconstruction_allowed:true,full_cost_metered:true,
    no_cross_arm_leakage:true,campaign_cap:{...cap},
    stages:[0,1,2].map(i=>({task:"task"+i,family:"family"+i,owner:"owner"+i,task_pin:hash(10+i),
      judge_pin:hash(20+i),task_registration:hash(30+i),release_receipt:hash(40+i),
      no_substitution:true,opened_in_order:true,cap:{...cap},
      selected_predecessor:i>0?hash(80+i-1):null,physical_withdrawal:hash(50+i),restoration:hash(60+i),predecessor_use_trace:hash(65+i),
      withdrawal_scope_only_predecessor:true,restoration_reproduces_retained:true,
      strict_acquisition:{old_language_obstruction:hash(70+i),machine_emitted_code:hash(80+i),
        independent_warrant:hash(90+i),native_fail_repair_pass:hash(100+i),protected_replay:hash(110+i),
        no_investigator_supplied_new_kind:true,machine_selected_continuation:true,unchanged_predecessor_transfer:true},
      arms:Object.fromEntries(["retained","ledger","ablation"].map((name,j)=>[name,{
        run:hash(120+i*3+j),independent_native_review:hash(130+i*3+j),input_history:i===0?hash(3):hash(140+i),
        cost_ledger:hash(150+i*3+j),complete:true,protected_ok:true,unknown_count:0,cost:{...cost},
        findings:i===0?["seed"]:name==="retained"?["common"+i,"extra"+i]:["common"+i],
        canonical_novel_findings_verified:true,acquired_capability:hash(80+i),
        acquired_finding_id:i===0?"seed":"extra"+i,capability_novelty_review:hash(170+i),capability_warrant:hash(180+i),native_acquisition_review:hash(190+i)
      }]))}))});
  return fixture();
}
function selftest(){
  const hash = n=>n.toString(16).padStart(64,"0");
  const fixture=syntheticFixture;
  const tests=[
    ["positive structural control",c=>{}, "ELIGIBLE_FOR_INDEPENDENT_REVIEW","ELIGIBLE_FOR_INDEPENDENT_REVIEW"],
    ["ledger tie",c=>c.stages[1].arms.ledger.findings.push("extra1"),"NOT_DEMONSTRATED"],
    ["ablation reconstructs",c=>c.stages[2].arms.ablation.findings.push("extra2"),"NOT_DEMONSTRATED"],
    ["only one downstream win",c=>{c.stages[2].arms.retained.findings=["common2"];c.stages[2].arms.retained.acquired_finding_id="common2"},"NOT_DEMONSTRATED"],
    ["retained loses comparator finding",c=>c.stages[1].arms.ledger.findings=["other"],"NOT_DEMONSTRATED"],
    ["different extras, no common causal gain",c=>{c.stages[1].arms.retained.findings=["a","b"];c.stages[1].arms.retained.acquired_finding_id="a";c.stages[1].arms.ledger.findings=["a"];c.stages[1].arms.ablation.findings=["b"]},"NOT_DEMONSTRATED"],
    ["unrestricted ledger missing",c=>c.comparator_unrestricted=false,"UNKNOWN"],
    ["reconstruction forbidden",c=>c.ablation_reconstruction_allowed=false,"UNKNOWN"],
    ["task selected after reveal",c=>c.registration_precedes_reveal=false,"UNKNOWN"],
    ["two distinct owners allowed",c=>c.stages[2].owner=c.stages[1].owner,"ELIGIBLE_FOR_INDEPENDENT_REVIEW"],
    ["one owner only",c=>{c.stages[2].owner=c.stages[0].owner;c.stages[1].owner=c.stages[0].owner},"UNKNOWN"],
    ["same family",c=>c.stages[2].family=c.stages[1].family,"UNKNOWN"],
    ["missing judge",c=>delete c.stages[1].judge_pin,"UNKNOWN"],
    ["task substituted",c=>c.stages[1].no_substitution=false,"UNKNOWN"],
    ["leaked history",c=>c.stages[1].arms.ablation.input_history=hash(999),"UNKNOWN"],
    ["shared discovery counted twice",c=>c.stages[2].arms.retained.findings.push("extra1"),"UNKNOWN"],
    ["unmetered human time",c=>delete c.stages[1].arms.ledger.cost.human_ms,"UNKNOWN"],
    ["exceeds per task budget",c=>c.stages[1].arms.retained.cost.native_calls=4,"UNKNOWN"],
    ["exceeds whole campaign budget",c=>c.stages[1].arms.retained.cost.native_calls=2,"UNKNOWN"],
    ["protected regression",c=>c.stages[1].arms.retained.protected_ok=false,"REJECTED_PROTECTED_REGRESSION"],
    ["comparator protected regression",c=>c.stages[1].arms.ledger.protected_ok=false,"UNKNOWN"],
    ["unknown outcome",c=>c.stages[2].arms.ledger.unknown_count=1,"UNKNOWN"],
    ["wrong predecessor removed",c=>c.stages[2].selected_predecessor=hash(999),"UNKNOWN"],
    ["restoration fails",c=>c.stages[2].restoration_reproduces_retained=false,"UNKNOWN"],
    ["new kind supplied by investigator",c=>c.stages[1].strict_acquisition.no_investigator_supplied_new_kind=false,"ELIGIBLE_FOR_INDEPENDENT_REVIEW","UNKNOWN"],
    ["discovery lineage not warrant",c=>delete c.stages[2].strict_acquisition.independent_warrant,"ELIGIBLE_FOR_INDEPENDENT_REVIEW","UNKNOWN"],
    ["no independent audit",c=>delete c.independent_audit,"UNKNOWN"],
    ["malformed hash",c=>c.stages[1].arms.retained.run="green","UNKNOWN"],
    ["malformed stage",c=>c.stages[1]=null,"UNKNOWN"],
    ["missing successor capability",c=>delete c.stages[2].arms.retained.acquired_capability,"UNKNOWN"],
    ["same capability counted again",c=>c.stages[2].arms.retained.acquired_capability=c.stages[1].arms.retained.acquired_capability,"UNKNOWN"],
    ["missing acquisition review",c=>delete c.stages[2].arms.retained.native_acquisition_review,"UNKNOWN"],
    ["missing predecessor use",c=>delete c.stages[2].predecessor_use_trace,"UNKNOWN"],
    ["extra unrelated discovery not successor",c=>c.stages[2].arms.retained.acquired_finding_id="common2","NOT_DEMONSTRATED"]
  ];
  return tests.map(([name,mut,g4,g23])=>{const c=fixture();mut(c);const got=assess(c);return {name,expected:g4,actual:got.g4,expected_g2g3:g23??null,actual_g2g3:got.g2g3,pass:got.g4===g4&&(!g23||got.g2g3===g23)}});
}
function releaseSelftest(){
  const hash=n=>n.toString(16).padStart(64,"0");
  const make=(n=3)=>{
    const c=syntheticFixture();
    c.registration_review=hash(1001);c.comparator_pin=hash(1002);
    c.permitted_tools_pin=hash(1003);c.permitted_information_pin=hash(1004);
    c.registered_tasks=c.stages.map((s,i)=>{
      const extra={source_pin:hash(1100+i),protected_tests_pin:hash(1200+i),
        contract_pin:hash(1300+i),owner_authority_receipt:hash(1400+i)};
      Object.assign(s,extra,{admission_receipt:hash(1500+i),
        admission_independently_accepted:true,previous_admission:i===0?c.registration_review:hash(1500+i-1)});
      return {task:s.task,family:s.family,owner:s.owner,task_pin:s.task_pin,judge_pin:s.judge_pin,
        task_registration:s.task_registration,cap:{...s.cap},...extra};
    });
    c.stages=c.stages.slice(0,n);
    return c;
  };
  const ask="ELIGIBLE_TO_REQUEST_INDEPENDENT_RELEASE",stop="WITHHOLD",complete="CAMPAIGN_COMPLETE";
  const tests=[
    ["initial opaque manifest",0,c=>{},ask,"task0"],
    ["one admitted stage",1,c=>{},ask,"task1"],
    ["two admitted stages",2,c=>{},ask,"task2"],
    ["three admitted stages",3,c=>{},complete],
    ["no independent manifest review",0,c=>delete c.registration_review,stop],
    ["missing third task commitment",0,c=>c.registered_tasks.pop(),stop],
    ["missing protected test commitment",0,c=>delete c.registered_tasks[2].protected_tests_pin,stop],
    ["duplicate task digest",0,c=>c.registered_tasks[2].task_pin=c.registered_tasks[1].task_pin,stop],
    ["same owner for all",0,c=>c.registered_tasks.forEach(t=>t.owner="one"),stop],
    ["invalid task ID type",0,c=>c.registered_tasks[2].task=99,stop],
    ["missing comparator identity",0,c=>delete c.comparator_pin,stop],
    ["changed source identity",1,c=>c.stages[0].source_pin=hash(999),stop],
    ["changed task budget",1,c=>c.stages[0].cap.native_calls++,stop],
    ["task reordering",2,c=>c.stages.reverse(),stop],
    ["unreviewed first stage",1,c=>c.stages[0].admission_independently_accepted=false,stop],
    ["missing stage admission receipt",1,c=>delete c.stages[0].admission_receipt,stop],
    ["broken chain",2,c=>c.stages[1].previous_admission=hash(999),stop],
    ["duplicate release receipt",2,c=>c.stages[1].release_receipt=c.stages[0].release_receipt,stop],
    ["strict acquisition failure stops",1,c=>c.stages[0].strict_acquisition.machine_selected_continuation=false,stop],
    ["later task after failed prior",2,c=>c.stages[0].strict_acquisition.machine_selected_continuation=false,stop],
    ["final report cannot hide early failure",3,c=>c.stages[0].strict_acquisition.machine_selected_continuation=false,stop],
    ["protected regression stops",1,c=>c.stages[0].arms.retained.protected_ok=false,stop],
    ["unmetered prior stage",1,c=>delete c.stages[0].arms.ledger.cost.cpu_ms,stop],
    ["over cumulative cap in prefix",2,c=>c.campaign_cap.native_calls=1,stop],
    ["missing matched history",1,c=>c.stages[0].arms.ledger.input_history=hash(999),stop],
    ["ablation reconstruction forbidden",0,c=>c.ablation_reconstruction_allowed=false,stop],
    ["missing causal restoration",2,c=>c.stages[1].restoration_reproduces_retained=false,stop],
    ["tie is not a fabricated win",3,c=>c.stages[1].arms.ledger.findings.push("extra1"),complete,undefined,"NOT_DEMONSTRATED"],
    ["prefix tie keeps strict acquisition gate separate",2,c=>c.stages[1].arms.ledger.findings.push("extra1"),ask,"task2"],
    ["null input",0,c=>null,stop],
  ];
  return tests.map(([name,n,mut,expected,next,g4])=>{
    let c=make(n);const mutated=mut(c);if(name==="null input")c=mutated;
    const got=assessRelease(c);
    return {name,expected,actual:got.release,next_task:got.next_task??null,reason:got.reason,
      pass:got.release===expected&&(next===undefined||got.next_task===next)&&
        (g4===undefined||got.g4===g4)};
  });
}
export {assess,selftest,assessRelease,releaseSelftest};
if(process.argv[2]==="--release-selftest"){const r=releaseSelftest();console.log(JSON.stringify(r,null,2));if(r.some(x=>!x.pass))process.exitCode=1;}else if(process.argv[2]==="--release"){try{console.log(JSON.stringify(assessRelease(JSON.parse(readFileSync(process.argv[3],"utf8"))),null,2));}catch(_){console.log(JSON.stringify(assessRelease(null)));process.exitCode=1;}}else if(process.argv[2]==="--selftest"){const r=selftest();console.log(JSON.stringify(r,null,2));if(r.some(x=>!x.pass))process.exitCode=1;}else if(process.argv[2])console.log(JSON.stringify(assess(JSON.parse(readFileSync(process.argv[2],"utf8"))),null,2));
