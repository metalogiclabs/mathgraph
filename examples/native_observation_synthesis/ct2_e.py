"""Bounded endogenous finite-algebra exploration; no open-ended CT2 claim."""
import itertools as it
import hashlib,json,pathlib
from mathgraph.discovery_scheduler import DiscoveryCandidate,make_policy,allocate_attention
from mathgraph.proposal_constructor_synthesis import synthesize_constructors_for_proposal,SUPPORTED_FAMILIES
from mathgraph.finite_magma import FiniteMagma,implication_false_certificate,equation_holds
from developmental_runtime import DevelopmentalState,Decision,EvidenceRef
OUT=pathlib.Path("ct2_e_artifacts");OUT.mkdir(exist_ok=True)
def save(name,obj):
    p=OUT/(name+".json");p.write_text(json.dumps(obj,sort_keys=True,indent=2))
    return p
def replay(s):
    r=DevelopmentalState.replay(json.loads(json.dumps(s.snapshot()))["events"])
    assert r.verify_event_chain() and r.state_hash()==s.state_hash()
    return r
def main():
    # One fixed language boundary, not a supplied sequence of tasks.
    terms=["x","y","z"]+["("+x+" * "+y+")" for x in ("x","y","z") for y in ("x","y","z")]
    eqs=[a+" = "+b for a,b in it.combinations(terms,2)]
    pairs=set(it.permutations(range(len(eqs)),2))
    state=DevelopmentalState();history=[];checks=0;seen=set();attempted=set()
    policy=make_policy("frontier")
    for step in range(16):
        # Generate investigations from current residual and available constructor vocabulary.
        if not pairs:break
        candidates=[DiscoveryCandidate(candidate_id=f,candidate_type="constructor",source="live residual",descension_target="constructor_synthesis",expected_residual_compression=len(pairs)/(len(eqs)*(len(eqs)-1)),expected_constructor_reuse=0.5,novelty_score=1.0,verification_cost=0.2) for f in sorted(SUPPORTED_FAMILIES-attempted)]
        if not candidates:break
        ranked,selected,invalid=allocate_attention(candidates,policy,top_k=1)
        assert not invalid and len(selected)==1 and not selected[0].can_promote_truth
        f=selected[0].candidate_id;attempted.add(f)
        before=len(pairs);new=0
        for obj in synthesize_constructors_for_proposal({"proposal_id":f,"proposal_family":f},max_n=3,max_tables_per_family=8):
            if obj.table_hash in seen:continue
            seen.add(obj.table_hash)
            m=FiniteMagma(tuple(map(tuple,obj.table)),f,obj.constructor_id)
            # Shared exact equation evaluation supplies residual candidates.
            truth=[equation_holds(e,m) for e in eqs];checks+=len(eqs)
            hits=sorted((a,b) for a,b in pairs if truth[a] and not truth[b])
            if not hits:continue
            certs=[]
            for a,b in hits:
                c=implication_false_certificate(eqs[a],eqs[b],m);checks+=1
                assert c.eq1_holds and c.eq2_violated
                certs.append(c.to_dict())
            p=save("table-"+obj.table_hash,{"table":obj.table,"certificates":certs})
            ev=EvidenceRef(verifier="MathGraph exhaustive finite magma checker",decision=Decision.VERIFIED,artifact=str(p),digest=hashlib.sha256(p.read_bytes()).hexdigest(),scope="these finite countermodels only")
            state.install_capability(obj.table_hash,{"requires":[],"provides":[obj.table_hash],"table":obj.table,"family":f},ev)
            pairs.difference_update(hits);new+=len(hits)
        state=replay(state)
        history.append({"step":step,"selected_family":f,"before":before,"after":len(pairs),"new_countermodels":new,"state_hash":state.state_hash()})
    save("state",state.snapshot())
    receipt={"scope":"bounded endogenous residual exploration using existing engines","equations":len(eqs),"initial_pairs":len(eqs)*(len(eqs)-1),"remaining_unknown":len(pairs),"verified_refutations":len(eqs)*(len(eqs)-1)-len(pairs),"checks":checks,"retained_tables":len(state.O),"history":history,"ct2":"UNKNOWN","limitations":["fixed equation grammar and constructor vocabulary","scheduler features are heuristic and largely tied","no learned constructor genesis","no independent comparator","unresolved pairs are UNKNOWN"]}
    save("receipt",receipt);print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
