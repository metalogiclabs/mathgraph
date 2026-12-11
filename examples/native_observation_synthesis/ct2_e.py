"""CT2-E: bounded executable inheritance probe, not protected CT2."""
import ct2_b as b
import ct2_d as d
import sympy as sp
import json, time, itertools
from developmental_runtime import DevelopmentalState

def parity_residual(rows, ys, prior, active):
    lookup=dict(zip(rows,ys))
    rules=[]; checks=0; rejected=0
    preferred=dict(prior)
    for c in b.FLIPS:
        pairs=[(y,lookup[b.flip(x,c)]) for x,y in lookup.items() if b.flip(x,c) in lookup]
        if len(pairs)<48 or not any(a for a,_ in pairs): continue
        signs=(preferred[c],-preferred[c]) if c in preferred else (1,-1)
        for sign in signs:
            valid=True
            for a,v in pairs:
                checks+=1
                if v!=sign*a:
                    valid=False;break
            if valid:
                rules.append((c,sign));break
            rejected+=1
        # Only directly observed rules are admitted; no exposed target used here.
    return rules,checks,rejected

def complete_scan(rows,ys):
    lookup=dict(zip(rows,ys)); rules=[];checks=0
    for c in b.FLIPS:
        pairs=[(y,lookup[b.flip(x,c)]) for x,y in lookup.items() if b.flip(x,c) in lookup]
        if len(pairs)<48 or not any(a for a,_ in pairs):continue
        for sign in (1,-1):
            outcomes=[v==sign*a for a,v in pairs];checks+=len(outcomes)
            if all(outcomes):rules.append((c,sign));break
    return rules,checks,0

def main():
    state=DevelopmentalState()
    stages=[]; prior=[]
    for i,(name,expr) in enumerate(b.FAMILIES):
        rows,ys=b.make_data(expr,93731+i)
        results={}
        inherited=[(tuple(c),s) for c,s in state.O["symmetry-policy"]["rules"]] if "symmetry-policy" in state.closure([]) else []
        for arm in ("passive","fresh_residual","retained","informed"):
            start=time.perf_counter()
            rules,checks,rejected=(complete_scan(rows,ys) if arm=="passive" else parity_residual(rows,ys,inherited if arm=="retained" else prior if arm=="informed" else [],True))
            # Freeze discovery before independent exact symbolic certification.
            assert b.verify_policy(expr,rules)
            solved=b.solve(rows,ys,rules,expr)
            results[arm]={"checks":checks,"rejected":rejected,"rules":rules,"expression":solved["expression"],"columns":solved["total_columns"],"seconds":time.perf_counter()-start}
        assert len({json.dumps(v["rules"]) for v in results.values()})==1
        assert len({v["expression"] for v in results.values()})==1
        prior=results["retained"]["rules"]
        ev=d.record("stage_"+str(i),results)
        state.install_capability("symmetry-policy",{"requires":[],"provides":["symmetry-policy"],"rules":json.loads(json.dumps(prior))},ev)
        state=d.restart(state)
        assert "symmetry-policy" in state.closure([])
        stages.append({"family":name,"arms":results})
    totals={a:sum(s["arms"][a]["checks"] for s in stages) for a in stages[0]["arms"]}
    receipt={"status":"PASS","scope":"authored polynomial parity ordering and short-circuit work; exact symbolic certification","stages":stages,"totals":totals,"ct2":"UNKNOWN","limitations":["no protected task boundary","no constructor genesis","candidate fitter still receives target for certification","counts only sign comparisons not full economics","informed comparator receives identical prior rules","no strict advantage assumed"]}
    d.record("ct2_e_receipt",receipt)
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
