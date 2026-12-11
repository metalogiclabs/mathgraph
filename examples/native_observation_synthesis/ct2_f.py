"""CT2-F: bounded constructive-language expansion, not open-ended genesis.
Existing MathGraph scheduler and exact finite checker, Triskelion persistence.
Compare recursive selection with matched random and exhaustive base controls.
"""
import itertools as it, random, json, hashlib, pathlib, time
from mathgraph.discovery_scheduler import DiscoveryCandidate,make_policy,allocate_attention
from mathgraph.proposal_constructor_synthesis import synthesize_constructors_for_proposal,SUPPORTED_FAMILIES
from mathgraph.magma_constructors import build_base_constructor_bank
from mathgraph.finite_magma import FiniteMagma, equation_holds, implication_false_certificate
from mathgraph.etp_terms import parse_equation
from developmental_runtime import DevelopmentalState,Decision,EvidenceRef
OUT=pathlib.Path("ct2_f_artifacts");OUT.mkdir(exist_ok=True)
def save(name,obj):
    p=OUT/(name+".json");p.write_text(json.dumps(obj,sort_keys=True,indent=2));return p
def ev(p):
    return EvidenceRef(verifier="MathGraph exhaustive finite countermodel replay",decision=Decision.VERIFIED,artifact=str(p),digest=hashlib.sha256(p.read_bytes()).hexdigest(),scope="specific certified implication refutations")
def replay(s):
    r=DevelopmentalState.replay(json.loads(json.dumps(s.snapshot()))["events"])
    assert r.verify_event_chain() and r.state_hash()==s.state_hash()
    return r
# Generate equations at two depths, canonicalize variable renamings and sides.
def equations():
    atoms=["x","y","z"]; shallow=atoms+[f"({a} * {b})" for a in atoms for b in atoms]
    terms=shallow+[f"({a} * {b})" for a in shallow for b in atoms if a not in atoms]+[f"({a} * {b})" for a in atoms for b in shallow if b not in atoms]
    out=set()
    for a,b in it.combinations(terms,2):
        out.add(min(parse_equation(a+" = "+b).canonical(),parse_equation(b+" = "+a).canonical()))
    return sorted(out)
def table(m):return tuple(tuple(row) for row in m.table)
def compose(a,b,kind):
    n=len(a)
    if kind=="post":return tuple(tuple(a[b[i][j]][b[j][i]] for j in range(n)) for i in range(n))
    if kind=="left":return tuple(tuple(a[b[i][j]][j] for j in range(n)) for i in range(n))
    if kind=="right":return tuple(tuple(a[i][b[i][j]] for j in range(n)) for i in range(n))
    if kind=="diag":return tuple(tuple(a[b[i][i]][b[j][j]] for j in range(n)) for i in range(n))
    raise ValueError(kind)
def main():
    eq=equations();parsed=list(map(parse_equation,eq));N=len(eq)
    # Fixed bounded task reservoir, split before any evaluations.
    rng=random.Random(19281);allpairs=list(it.permutations(range(N),2));rng.shuffle(allpairs)
    train=set(allpairs[:12000]);test=set(allpairs[12000:24000])
    bank={m.table_hash:m for m in build_base_constructor_bank(max_n=3)}
    for f in sorted(SUPPORTED_FAMILIES):
        for o in synthesize_constructors_for_proposal({"proposal_id":f,"proposal_family":f},max_n=3,max_tables_per_family=32):
            m=FiniteMagma(tuple(map(tuple,o.table)),f,o.constructor_id);bank[m.table_hash]=m
    cache={}
    def signature(m):
        if m.table_hash not in cache:cache[m.table_hash]=[equation_holds(e,m) for e in parsed]
        return cache[m.table_hash]
    def hits(m,pairs):
        v=signature(m);return {(a,b) for a,b in pairs if v[a] and not v[b]}
    base_train=set(train);base_test=set(test)
    for m in bank.values():base_train-=hits(m,base_train);base_test-=hits(m,base_test)
    # All base tables exhausted before any extension. Candidate generation only
    # uses training residual; protected residual is evaluated after selection.
    base_ids=set(bank)
    def arm(mode):
        nonlocal cache
        cache={} # no cross-arm cached evaluations
        local=dict(bank);state=DevelopmentalState();res=set(base_train);seen=set(base_ids)
        # Retain the base repertoire as supplied primitives, not acquired truth.
        for k,m in sorted(bank.items()):
            p=save("base-"+k,{"table":m.table,"bounded_valid_carrier":True})
            state.install_capability(k,{"requires":[],"provides":[k],"table":m.table},ev(p))
        trace=[];selected=[];spent=0;r=random.Random(8192);start=time.perf_counter()
        for gen in range(4):
            pool={}
            # Use actual active developmental closure to make later compositions.
            available=sorted(set(local)&state.closure([],max_rounds=16))
            # Rank parents by their existing empirical contribution, never protected data.
            ranked=sorted(available,key=lambda k:(-len(hits(local[k],train)),k))[:32]
            for a,b in it.product(ranked,repeat=2):
                if local[a].n!=local[b].n:continue
                for op in ("post","left","right","diag"):
                    m=FiniteMagma(compose(table(local[a]),table(local[b]),op),"composed",op)
                    k=m.table_hash
                    if k not in seen and k not in pool:pool[k]=(m,a,b,op)
            if not pool or not res:break
            ids=sorted(pool);r.shuffle(ids);ids=ids[:160]
            proposals=[]
            gains={}
            for k in ids:
                m,a,b,op=pool[k];h=hits(m,res);spent+=1;gains[k]=h
                proposals.append(DiscoveryCandidate(candidate_id=k,candidate_type="constructor",source="current residual",descension_target="constructor_synthesis",expected_residual_compression=len(h)/max(1,len(res)),expected_certificate_value=float(bool(h)),novelty_score=1,verification_cost=0.2))
            if mode=="residual":
                _,chosen,invalid=allocate_attention(proposals,make_policy("frontier"),top_k=8);assert not invalid
                order=[c.candidate_id for c in chosen]
            else:order=ids[:8]
            before=len(res);admitted=[]
            for k in order:
                m,a,b,op=pool[k];h=gains[k]&res;seen.add(k)
                if not h:continue
                certs=[]
                for i,j in sorted(h):
                    c=implication_false_certificate(eq[i],eq[j],m);assert c.eq1_holds and c.eq2_violated;certs.append(c.to_dict())
                p=save(mode+"-"+k,{"constructor":op,"parents":[a,b],"table":m.table,"certificates":certs})
                state.install_capability(k,{"requires":[a,b],"provides":[k],"table":m.table,"operator":op},ev(p))
                local[k]=m;res-=h;selected.append(k);admitted.append(k)
            state=replay(state)
            trace.append({"generation":gen,"before":before,"after":len(res),"candidate_pool":len(pool),"evaluated":len(ids),"admitted":admitted,"state_hash":state.state_hash()})
        remaining=set(base_test)
        for k in selected:
            m=local[k];h=hits(m,remaining)
            for i,j in h:
                c=implication_false_certificate(eq[i],eq[j],m);assert c.eq1_holds and c.eq2_violated
            remaining-=h
        save(mode+"-state",state.snapshot())
        # Remove one acquired ancestor and measure actual closure descendants.
        causal=[]
        for k in selected:
            trial=replay(state);before=trial.closure([])
            p=save(mode+"-ablate-"+k,{"intervention":"revoke acquired constructor","id":k})
            trial.revoke(k,ev(p),reason="controlled ablation")
            after=trial.closure([])
            causal.append({"ancestor":k,"lost_descendants":sorted((before-after)&set(selected)-{k})})
        return {"trace":trace,"evaluated_candidates":spent,"train_gain":len(base_train)-len(res),"protected_gain":len(base_test)-len(remaining),"admitted":len(selected),"causal":causal,"seconds":time.perf_counter()-start}
    result={"equations":N,"train_pairs":len(train),"protected_pairs":len(test),"base_tables":len(bank),"base_train_remaining":len(base_train),"base_protected_remaining":len(base_test),"arms":{m:arm(m) for m in ("residual","random")},"scope":"bounded exposed grammar, deterministic split; no independent CT2 qualification","limitations":["fixed composition meta-language","protected split not external","base repertoire finite, not exhaustive over all magmas","candidate probes use exact checker and must be charged","no full economics","no unrestricted informed comparator"],"ct2":"UNKNOWN"}
    save("receipt",result);print(json.dumps(result,indent=2))
if __name__=="__main__":main()
