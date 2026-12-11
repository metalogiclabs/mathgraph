"""CT2-C integration smoke test, not independent developmental qualification."""
import json, pathlib, hashlib, time
import ct2_b as b
from developmental_runtime import DevelopmentalState, Decision, EvidenceRef

OUT=pathlib.Path("ct2_c_artifacts")
OUT.mkdir(exist_ok=True)
def write(name,obj):
    p=OUT/name
    p.write_text(json.dumps(obj,sort_keys=True,indent=2))
    return p
def evidence(p,scope):
    return EvidenceRef(verifier="SymPy exact polynomial identity + MathGraph modular synthesis",decision=Decision.VERIFIED,artifact=str(p),digest=hashlib.sha256(p.read_bytes()).hexdigest(),scope=scope)
def main():
    state=DevelopmentalState()
    results=[]
    for i,(name,expr) in enumerate(b.FAMILIES):
        start=time.perf_counter()
        rows,ys=b.make_data(expr,93731+i)
        rules,checks=b.learn(rows,ys,b.FLIPS)
        assert b.verify_policy(expr,rules)
        result=b.solve(rows,ys,rules,expr)
        payload={"family":name,"rules":rules,"result":result,"checks":checks,"source_sha256":b.e.digest(b.__file__)}
        p=write(name+".json",payload)
        cap={"requires":[],"provides":["verified:"+name],"rules":json.loads(json.dumps(rules)),"expression":result["expression"]}
        ev=evidence(p,"exposed exact polynomial identity; family-local only")
        state.install_capability(name,cap,ev,scope={"family":name})
        assert name in state.active_capabilities({"family":name})
        assert name not in state.active_capabilities({"family":"other"})
        results.append({"family":name,"seconds":time.perf_counter()-start,"digest":ev.digest,"columns":result["total_columns"]})
    snap=write("state.json",state.snapshot())
    restored=DevelopmentalState.replay(json.loads(snap.read_text())["events"])
    assert restored.verify_event_chain() and restored.state_hash()==state.state_hash()
    name="determinant"
    assert "verified:"+name in restored.closure([])
    # Verify the actual lifecycle observation on a disposable replay before
    # admitting it to the measured runtime; this is not mathematical proof.
    trial=DevelopmentalState.replay(json.loads(snap.read_text())["events"])
    provisional=EvidenceRef(verifier="lifecycle test fixture",decision=Decision.VERIFIED,artifact="fixture",digest="fixture")
    trial.revoke(name,provisional,reason="test")
    assert "verified:"+name not in trial.closure([])
    p=write("withdrawal.json",{"family":name,"before":True,"after":False,"boundary":"disposable runtime lifecycle observation"})
    ev=EvidenceRef(verifier="executed V158 lifecycle assertion",decision=Decision.VERIFIED,artifact=str(p),digest=hashlib.sha256(p.read_bytes()).hexdigest(),scope="runtime mechanics only")
    restored.revoke(name,ev,reason="measured withdrawal")
    assert name not in restored.active_capabilities({"family":name})
    assert "verified:"+name not in restored.closure([])
    recovered=DevelopmentalState.replay(json.loads(snap.read_text())["events"])
    assert recovered.state_hash()==state.state_hash()
    assert "verified:"+name in recovered.closure([])
    write("receipt.json",{"status":"PASS","scope":"native MathGraph to V158 admission/replay smoke test","stages":results,"restart_exact":True,"withdrawal":True,"restoration":True,"state_hash":state.state_hash(),"ct2":"UNKNOWN","limitations":["no autonomous constructor discovery","no economic comparator","no Nucleus integration","runtime trusts caller evidence","restoration from original snapshot, not forward reinstatement"]})
    print((OUT/"receipt.json").read_text())
if __name__=="__main__":main()
