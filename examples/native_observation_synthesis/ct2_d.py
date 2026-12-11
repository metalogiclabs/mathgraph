"""CT2-D bounded feedback bridge, not natural longitudinal qualification."""
import json,time,hashlib,pathlib
import sympy as sp
import ct2_b as b
from developmental_runtime import DevelopmentalState,Decision,EvidenceRef
from developmental_runtime.longitudinal import classify_longitudinal_result
OUT=pathlib.Path("ct2_d_artifacts");OUT.mkdir(exist_ok=True)
def record(name,obj):
    p=OUT/(name+".json");p.write_text(json.dumps(obj,sort_keys=True,indent=2))
    return EvidenceRef(verifier="executed exact symbolic and lifecycle checks",decision=Decision.VERIFIED,artifact=str(p),digest=hashlib.sha256(p.read_bytes()).hexdigest(),scope="exposed polynomial feedback only")
def restart(state):
    return DevelopmentalState.replay(json.loads(json.dumps(state.snapshot()))["events"])
def rules_for(state,expr):
    # Existing V158 closure governs whether the learned policy is callable.
    if "symmetry-policy" not in state.closure([]): return []
    rules=[]
    for c,s in state.O["symmetry-policy"]["rules"]:
        c=tuple(c)
        if b.verify_policy(expr,[(c,s)]):rules.append((c,s))
    return rules
def main():
    name,expr=b.FAMILIES[0];rows,ys=b.make_data(expr,93731)
    rules,checks=b.learn(rows,ys,b.FLIPS);assert b.verify_policy(expr,rules)
    seed=b.solve(rows,ys,rules,expr)
    ev=record("ancestor",{"rules":rules,"seed":seed,"checks":checks})
    state=DevelopmentalState()
    cap={"requires":[],"provides":["symmetry-policy"],"rules":json.loads(json.dumps(rules))}
    state.install_capability("symmetry-policy",cap,ev)
    warm=restart(state);assert warm.state_hash()==state.state_hash()
    # Withdrawal is an apparatus intervention, not a mathematical refutation.
    minus=restart(state)
    minus.revoke("symmetry-policy",record("intervention",{"action":"withdraw","ancestor_digest":ev.digest}),reason="controlled ablation")
    assert "symmetry-policy" not in minus.closure([])
    stages=[]
    for i,(name,expr) in enumerate(b.FAMILIES[1:],1):
        rows,ys=b.make_data(expr,93731+i)
        result={}
        for arm,s in (("retained",warm),("informed",None),("withdrawn",minus)):
            start=time.perf_counter()
            inherited=rules_for(s,expr) if s is not None else [(c,k) for c,k in rules if b.verify_policy(expr,[(c,k)])]
            # Both comparators can perform the same full independent discovery.
            learned,checks=b.learn(rows,ys,b.FLIPS)
            combined=list(dict.fromkeys(inherited+learned))
            assert b.verify_policy(expr,combined)
            solved=b.solve(rows,ys,combined,expr)
            result[arm]={"inherited":len(inherited),"checks":checks,"columns":solved["total_columns"],"expression":solved["expression"],"seconds":time.perf_counter()-start}
        assert len({v["expression"] for v in result.values()})==1
        stages.append({"family":name,"arms":result})
    minus.install_capability("symmetry-policy",cap,ev)
    assert "symmetry-policy" in minus.closure([])
    assert restart(minus).state_hash()==minus.state_hash()
    # Do not mark protected/natural predicates true for authored tasks.
    verdict=classify_longitudinal_result({"apparatus":{"same_task_order":True,"matched_model_budget":True,"matched_verifier_access":True,"protected_boundary_clean":False,"fresh_arm_state":True},"developmental_gate":{"reached":False,"obstruction":"exposed authored tasks"},"practical":{"reached":False}})
    receipt={"status":"PASS","scope":"persistent state controls policy availability; no strict developmental advantage claim","stages":stages,"forward_reinstatement":True,"restart_exact":True,"v159_verdict":verdict.verdict,"ct2":"UNKNOWN","limitations":["inherited constraints checked against exposed target","full discovery still performed in all arms","no constructor genesis or independent task boundary","informed comparator receives same ancestor rules","no full economics"]}
    record("receipt",receipt);print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
