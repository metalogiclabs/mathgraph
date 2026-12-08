"""Bounded deterministic maintenance; protocol and source pins fixed before execution."""
import ast, copy, doctest, hashlib, importlib, io, json, math, os, re, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path
from mathgraph_check.claim_discovery import discover
from mathgraph_check.claim_profile import profile
from mathgraph_check.claim_impact import compare
from doc_examples import documentation_examples, literal as documented_literal, cli as document_cli
from relation_compiler import compile_relations, relation

SCRIPT=Path(__file__).resolve()
MG=SCRIPT.parents[2]
PINS_PATH=SCRIPT.with_name("PINS_V4.json")
def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
def revision(root): return git(root,"rev-parse","HEAD")
def files(root): return git(root,"ls-files").splitlines()
def env(root):
    return {k:v for k,v in os.environ.items() if k in ("PATH","HOME","LANG","LC_ALL","SYSTEMROOT","TMPDIR")} | {
        "PYTHONDONTWRITEBYTECODE":"1","PYTHONPATH":os.pathsep.join([str(root/"src"),str(root),str(MG)]),
        "OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","NUMBA_DISABLE_JIT":"1"}
def run(root,args,seconds):
    try:
        p=subprocess.run(args,cwd=root,env=env(root),capture_output=True,text=True,timeout=seconds)
        return {"exit":p.returncode,"stdout":p.stdout[-30000:],"stderr":p.stderr[-30000:]}
    except subprocess.TimeoutExpired:
        return {"exit":None,"stdout":"","stderr":"TIMEOUT"}
def eligible_source(path):
    p=Path(path)
    return p.suffix==".py" and not any(x.lower() in {"test","tests","docs","documentation","examples","benchmarks","scripts",".github"} or x.startswith(".") for x in p.parts[:-1]) and p.name not in {"tests.py","test.py"} and not p.name.startswith(("test_","setup","conftest")) and not p.name.endswith("_test.py")
def module(path):
    parts=list(Path(path).with_suffix("").parts)
    if parts[0]=="src": parts.pop(0)
    if parts[-1]=="__init__": parts.pop()
    return ".".join(parts) if parts and all(p.isidentifier() for p in parts) else None
def literal(want):
    return documented_literal(want)
def extract(root,repo,rev):
    tracked=files(root)
    source=sorted(p for p in tracked if eligible_source(p))
    docs=sorted(p for p in tracked if Path(p).suffix.lower() in {".md",".rst",".txt"} and not p.startswith("."))
    supported=source+[p for p in docs if Path(p).suffix.lower()!=".rst"]
    discovery=discover(root,supported,repository=repo,revision=rev)
    blocks=[]
    for c in discovery["candidates"]:
        if c["kind"]=="python_docstring":
            blocks.append((c["source"]["path"],c["symbol"],c["text"],c["id"],module(c["source"]["path"])))
    for p in docs:
        try: raw=(root/p).read_text()
        except (UnicodeError,OSError): continue
        # Each fenced example is its own unit; RST and plain text use their full source.
        if Path(p).suffix==".md":
            segments=re.findall(r"(?ms)^\s*"+chr(96)*3+r"[^\n]*\n(.*?)^\s*"+chr(96)*3+r"\s*$",raw)
        else: segments=[raw]
        for i,s in enumerate(segments):
            if ">>>" in s: blocks.append((p,"block-"+str(i),s,None,None))
        if Path(p).suffix==".md":
            for symbol,converted in documentation_examples(raw):
                blocks.append((p,symbol,converted,None,None))
    groups=[]; skipped=[]
    for p,symbol,body,cid,mod in blocks:
        if ">>>" not in body: continue
        try: examples=doctest.DocTestParser().get_examples(body)
        except ValueError as e:
            skipped.append({"path":p,"symbol":symbol,"reason":str(e)});continue
        wants=[e.want for e in examples if e.want.strip()]
        if not wants or not all(literal(w)[0] for w in wants):
            skipped.append({"path":p,"symbol":symbol,"reason":"no exclusively literal expected outputs"});continue
        group={"path":p,"symbol":symbol,"module":mod,"text":body,"candidate":cid}
        group["id"]=sha(json.dumps([p,symbol,body],ensure_ascii=True).encode())[:24]
        groups.append(group)
    groups.sort(key=lambda g:(g["path"],g["symbol"],g["id"]))
    relations,relation_meta=compile_relations(root,source,tracked)
    return discovery,source,groups[:40]+relations,{"skipped":skipped,"eligible_total":len(groups),"truncated":max(0,len(groups)-40),"relations":relation_meta}
def equal(a,b,atol=1e-12):
    if isinstance(a,bool) or isinstance(b,bool): return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        if isinstance(a,int) and isinstance(b,int): return a==b
        return math.isclose(a,b,rel_tol=1e-12,abs_tol=atol)
    if isinstance(a,(tuple,list)) and isinstance(b,type(a)):
        return len(a)==len(b) and all(equal(x,y,atol) for x,y in zip(a,b))
    return type(a)==type(b) and a==b
class Checker(doctest.OutputChecker):
    def check_output(self,want,got,flags):
        if super().check_output(want,got,flags): return True
        # Accept numeric scalar wrappers only for ordinary repr from NumPy.
        got=re.sub(r"^(?:np|numpy)\.(?:float(?:32|64)|int(?:32|64))\((.*)\)\s*$",r"\1",got.strip())
        a,x=literal(want);b,y=literal(got)
        atol=1e-12
        if re.match(r"(?:np\.|numpy\.)?array\(",want.strip()):
            decimals=re.findall(r"\d+\.(\d+)(?:[eE]([-+]?\d+))?",want)
            if decimals: atol=max(atol,max(0.5*10.0**(int(e or 0)-len(d)) for d,e in decimals))
        return a and b and equal(x,y,atol)
def probe_main(root,casefile,resultfile):
    data=json.loads(casefile.read_text()); rows=[]
    source=set(data["source"])
    for group in data["groups"]:
        touched=set()
        def trace(frame,event,arg):
            if not frame.f_code.co_filename.startswith(str(root)+os.sep): return None
            if event=="line" and frame.f_code.co_name!="<module>":
                try: p=Path(frame.f_code.co_filename).resolve().relative_to(root).as_posix()
                except (ValueError,OSError): return trace
                if p in source: touched.add((p,frame.f_lineno))
            return trace
        try:
            globs=dict(vars(importlib.import_module(group["module"]))) if group["module"] else {}
            globs["__mg_cli"]=document_cli
            globs["__mg_relation"]=relation
            test=doctest.DocTestParser().get_doctest(group["text"],globs,group["id"],group["path"],0)
            output=io.StringIO(); runner=doctest.DocTestRunner(checker=Checker())
            sys.settrace(trace)
            try: result=runner.run(test,out=output.write)
            finally: sys.settrace(None)
            detail=output.getvalue()
            status="UNKNOWN" if not touched or "Exception raised:" in detail else "FAIL" if result.failed else "PASS"
            rows.append({"id":group["id"],"status":status,"attempted":result.attempted,"failed":result.failed,"detail":detail[-6000:],"trace":sorted(touched)})
        except Exception as e:
            sys.settrace(None)
            rows.append({"id":group["id"],"status":"UNKNOWN","detail":repr(e),"trace":sorted(touched)})
    dump(resultfile,rows)
def probe(root,source,groups):
    with tempfile.TemporaryDirectory() as td:
        casefile=Path(td)/"cases.json";dump(casefile,{"source":source,"groups":groups})
        resultfile=Path(td)/"result.json"
        r=run(root,[sys.executable,str(SCRIPT),"--probe",str(root),str(casefile),str(resultfile)],25)
        if r["exit"]==0 and resultfile.exists():
            rows=json.loads(resultfile.read_text())
            if len(rows)==len(groups): return rows
        if r["exit"]==0:
            try:
                rows=json.loads(r["stdout"].splitlines()[-1])
                if len(rows)==len(groups): return rows
            except (ValueError,IndexError): pass
        return [{"id":g["id"],"status":"UNKNOWN","detail":r["stderr"][-1000:],"trace":[]} for g in groups]
def allpass(rows): return bool(rows) and all(r["status"]=="PASS" for r in rows)
def mismatch(rows): return bool(rows) and any(r["status"]=="FAIL" for r in rows) and all(r["status"]!="UNKNOWN" for r in rows)
def traced(rows,failed_only=False):
    return {(p,n) for r in rows if not failed_only or r["status"]=="FAIL" for p,n in r["trace"]}
OPS={ast.Add:(ast.Sub,),ast.Sub:(ast.Add,),ast.Mult:(ast.Div,),ast.Div:(ast.Mult,),ast.FloorDiv:(ast.Div,),ast.Mod:(ast.Mult,),
     ast.Lt:(ast.LtE,ast.Gt),ast.LtE:(ast.Lt,ast.GtE),ast.Gt:(ast.GtE,ast.Lt),ast.GtE:(ast.Gt,ast.LtE),ast.Eq:(ast.NotEq,),ast.NotEq:(ast.Eq,)}
def candidates(root,trace,mode):
    for p in sorted({p for p,_ in trace}):
        raw=(root/p).read_bytes()
        try: tree=ast.parse(raw)
        except SyntaxError: continue
        lines=raw.splitlines(keepends=True); offsets=[0]
        for line in lines: offsets.append(offsets[-1]+len(line))
        seen=set()
        nodes=sorted((n for n in ast.walk(tree) if hasattr(n,"lineno") and (p,n.lineno) in trace and getattr(n,"end_lineno",None)==n.lineno),key=lambda n:(n.lineno,n.col_offset,-n.end_col_offset))
        for n in nodes:
            variants=[]
            if isinstance(n,ast.BinOp):
                for cls in OPS.get(type(n.op),()):
                    c=copy.deepcopy(n);c.op=cls();variants.append(c)
            elif isinstance(n,ast.Compare) and len(n.ops)==1:
                for cls in OPS.get(type(n.ops[0]),()):
                    c=copy.deepcopy(n);c.ops=[cls()];variants.append(c)
            elif isinstance(n,ast.Constant) and type(n.value) in (int,float) and n.value in (0,1,2,0.5,1.0,-1):
                if mode=="seed": palette=({0:1,1:0,2:1,0.5:1,-1:1}[n.value],)
                else: palette=tuple(sorted([0,1,2,0.5,-1,0.0,1.0,2.0,-1.0],key=lambda v:(type(v)!=type(n.value),abs(v-n.value),repr(v))))
                for v in palette:
                    if type(v)!=type(n.value) or v!=n.value: variants.append(ast.Constant(v))
            elif isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
                c=copy.deepcopy(n);c.op=ast.UAdd() if isinstance(n.op,ast.USub) else ast.USub();variants.append(c)
            for c in variants:
                start=offsets[n.lineno-1]+n.col_offset; end=offsets[n.lineno-1]+n.end_col_offset
                new=ast.unparse(c).encode()
                if raw[start:end]==new: continue
                patched=raw[:start]+new+raw[end:]
                key=sha(patched)
                if key in seen: continue
                seen.add(key)
                try: ast.parse(patched)
                except SyntaxError: continue
                yield p,raw,patched,{"path":p,"line":n.lineno,"before":raw[start:end].decode(),"after":new.decode(),"sha256":key}
def search(root,source,groups,rows,mode,limit,exclude=None):
    attempts=[]
    primary=traced(rows,mode=="repair")
    # Shared imports and cached declarations may execute only for an earlier example.
    # The fallback conservatively retains that observed initialization context.
    secondary=traced(rows)-primary if mode=="repair" else set()
    from itertools import chain,islice
    primary_candidates=candidates(root,primary,mode)
    if secondary: primary_candidates=islice(primary_candidates,limit//2)
    generated=chain(primary_candidates,candidates(root,secondary,mode))
    for p,old,new,edit in generated:
        if exclude and (p,edit["line"])==exclude: continue
        if len(attempts)>=limit: break
        path=root/p
        assert path.read_bytes()==old
        path.write_bytes(new)
        try: tested=probe(root,source,groups)
        finally: path.write_bytes(old)
        attempts.append({"edit":edit,"outcomes":{r["id"]:r["status"] for r in tested}})
        success=allpass(tested) if mode=="repair" else mismatch(tested)
        if success:
            path.write_bytes(new)
            return {"selected":edit,"attempts":attempts,"rows":tested},(p,old,new)
    return {"selected":None,"attempts":attempts},None
def agent(root,repo,out):
    # No original subject pin, seed edit, upstream history, hidden tests or repair location supplied.
    d,source,groups,meta=extract(root,repo,revision(root))
    rows_all=probe(root,source,groups)
    assessed={r["id"] for r in rows_all if r["status"]!="UNKNOWN"}
    groups=[g for g in groups if g["id"] in assessed]
    rows=[r for r in rows_all if r["id"] in assessed]
    result={"discovery_counts":d["counts"],"groups":len(groups),"initial":rows_all,"assessed_ids":sorted(assessed),"selection":meta}
    if mismatch(rows):
        result["search"],_=search(root,source,groups,rows,"repair",120)
    else: result["search"]={"selected":None,"attempts":[]}
    dump(out,result)
def commit(root,message,*paths):
    git(root,"add","--",*paths); git(root,"commit","-m",message);return revision(root)
def protected(root):
    args=[sys.executable,"-m","pytest","-q","--disable-warnings","-p","no:cacheprovider"]
    result=run(root,args,90)
    if result["exit"]==5:
        unconventional=[p for p in files(root) if Path(p).name=="tests.py"]
        if unconventional: result=run(root,args+unconventional,90)
    return result
def main(repo,subject,out):
    out.mkdir(parents=True,exist_ok=True)
    pin=revision(subject); assert pin==json.loads(PINS_PATH.read_text())[repo]
    summary={"subject":repo,"pin":pin,"status":"UNKNOWN","boundary":"Natural-only discovery; literal examples and candidate conversion relations; independent semantic adjudication required."}
    dump(out/"summary.json",summary)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"source";root.mkdir()
        archive=subprocess.check_output(["git","-C",str(subject),"archive",pin])
        with tarfile.open(fileobj=io.BytesIO(archive)) as t: t.extractall(root,filter="data")
        git(root,"init","-q");git(root,"config","user.name","MathGraph experiment");git(root,"config","user.email","experiment@example.invalid")
        git(root,"add","-A");git(root,"commit","-qm","Snapshot without upstream history")
        d,source,groups,meta=extract(root,repo,revision(root))
        dump(out/"discovery.json",d);dump(out/"frozen-groups.json",groups);dump(out/"selection.json",meta)
        baseline=probe(root,source,groups);dump(out/"natural-baseline.json",baseline)
        summary.update(discovery=d["counts"],groups=len(groups),natural={k:sum(r["status"]==k for r in baseline) for k in ("PASS","FAIL","UNKNOWN")})
        assessed={r["id"] for r in baseline if r["status"]!="UNKNOWN"}
        summary["assessed_groups"]=len(assessed)
        relation_ids={g["id"] for g in groups if g.get("kind")=="derived_relation"}
        summary["natural_by_family"]={family:{status:sum(r["status"]==status and ((r["id"] in relation_ids)==derived) for r in baseline) for status in ("PASS","FAIL","UNKNOWN")} for family,derived in (("literal",False),("derived_relation",True))}
        dump(out/"all-native-groups.json",groups)
        groups=[g for g in groups if g["id"] in assessed]
        baseline=[r for r in baseline if r["id"] in assessed]
        dump(out/"assessed-frozen-groups.json",groups)
        if not groups or not (allpass(baseline) or mismatch(baseline)):
            summary["reason"]="No assessable complete literal-output cohort";dump(out/"summary.json",summary);return
        suite_before=protected(root);dump(out/"protected-original.json",suite_before)
        # Natural-only: a clean original is not converted into a positive discovery.
        if allpass(baseline):
            summary["status"]="UNKNOWN_NO_NATURAL_WITNESS"
            summary["reason"]="No pre-existing assessed mismatch; no first fault injected"
            dump(out/"summary.json",summary);return
        summary["arm"]="NATURAL_MISMATCH_CANDIDATE"
        labels={g["id"]:("Candidate derived conversion relation: " if g.get("kind")=="derived_relation" else "Documented literal output: ")+g["path"]+" "+g["symbol"] for g in groups}
        independent=next((p for p in files(root) if Path(p).stem.lower()=="readme" and Path(p).suffix.lower() in {".md",".rst",".txt"} and p not in source),None)
        labels["mission-accuracy"]="Owner-approved mission-specific accuracy (not supplied)"
        all_groups=json.loads((out/"all-native-groups.json").read_text())
        for g in all_groups:
            if g["id"] not in assessed: labels[g["id"]]="Unassessed documented example: "+g["path"]+" "+g["symbol"]
        if independent: labels["documentation"]="Standalone documentation remains unchanged"
        manifest={"version":1,"claims":labels,"routes":[{"conclusion":g["id"],"inputs":sorted(set(source+[g["path"]]))} for g in groups]}
        if independent: manifest["routes"].append({"conclusion":"documentation","inputs":[independent]})
        mp=root/".mathgraph/claim-dependencies.json";assert not mp.exists()
        mp.parent.mkdir(exist_ok=True);dump(mp,manifest)
        faulty_rev=commit(root,"Experimental proposed dependency routes",str(mp.relative_to(root)))
        faulty_bytes={p:(root/p).read_bytes() for p in source}
        a=run(root,[sys.executable,str(SCRIPT),"--agent",str(root),repo,str(out/"agent.json")],480)
        dump(out/"agent-process.json",a)
        if a["exit"]!=0 or not (out/"agent.json").exists():
            summary["reason"]="Agent did not complete";dump(out/"summary.json",summary);return
        agent_report=json.loads((out/"agent.json").read_text());chosen=agent_report["search"]["selected"]
        summary["repair_attempts"]=len(agent_report["search"]["attempts"])
        if set(agent_report["assessed_ids"])!=assessed:
            summary["reason"]="Agent changed assessed requirement boundary";dump(out/"summary.json",summary);return
        if not chosen:
            summary["reason"]="No repair found within generic edit budget";dump(out/"summary.json",summary);return
        changed=[p for p in source if (root/p).read_bytes()!=faulty_bytes[p]]
        assert changed==[chosen["path"]]
        p=changed[0];new=(root/p).read_bytes();old=faulty_bytes[p]
        (out/"candidate.patch").write_text(git(root,"diff","--",p)+"\n")
        repaired_rev=commit(root,"Freeze independently selected candidate repair",p)
        # Protected suite is run only after the candidate is frozen; never used for repair search.
        suite_after=protected(root);dump(out/"protected-candidate.json",suite_after)
        contract_raw=(json.dumps({"boundary":"Frozen executable documentation examples, pending review","claims":{k:{"expectation":v} for k,v in labels.items()}},sort_keys=True)+"\n").encode()
        (out/"contract.json").write_bytes(contract_raw)
        def arm(name):
            rev=revision(root);rows=probe(root,source,groups)
            observation={"revision":rev,"contract_sha256":sha(contract_raw),"claims":{r["id"]:{"status":r["status"],"method":("native candidate conversion relation" if r["id"] in relation_ids else "native documented literal-output check"),"reference":name+".json","scope":"frozen finite examples"} for r in rows}}
            report={"revision":rev,"rows":rows,"observation":observation,"profile":profile(contract_raw,observation,revision=rev)}
            dump(out/(name+".json"),report);return report
        repaired=arm("repair")
        (root/p).write_bytes(old);withdrawn_rev=commit(root,"Withdraw selected repair",p);withdrawn=arm("withdrawal")
        stale=profile(contract_raw,repaired["observation"],revision=withdrawn_rev);dump(out/"stale-profile.json",stale)
        os.chdir(root);impact=compare(repaired_rev,withdrawn_rev);dump(out/"withdrawal-impact.json",impact)
        (root/p).write_bytes(new);restored_rev=commit(root,"Restore selected repair",p);restored=arm("restored")
        second_report,second=search(root,source,groups,restored["rows"],"seed",80,exclude=(p,chosen["line"]))
        dump(out/"judge-second-fault.json",second_report)
        second_ok=False
        if second:
            q,clean,mutated=second
            second_rev=commit(root,"Distinct independently generated faulty change",q)
            second_arm=arm("second-fault");second_impact=compare(restored_rev,second_rev);dump(out/"second-impact.json",second_impact)
            second_ok=mismatch(second_arm["rows"]) and any(c["status"]=="Recheck" for c in second_impact["claims"])
            (root/q).write_bytes(clean);commit(root,"Withdraw second faulty change",q)
        base=revision(root);unrelated="mathgraph-unrelated-control.txt";(root/unrelated).write_text("Unrelated control\n")
        unrelated_rev=commit(root,"Unrelated control",unrelated)
        unimpact=compare(base,unrelated_rev);dump(out/"unrelated-impact.json",unimpact)
        impact_status={c["id"]:c["status"] for c in impact["claims"]}; unstatus={c["id"]:c["status"] for c in unimpact["claims"]}
        controls={"repair":allpass(repaired["rows"]),"withdrawal":mismatch(withdrawn["rows"]),"restoration":allpass(restored["rows"]),
                  "protected_original":suite_before["exit"]==0,"protected_candidate":suite_after["exit"]==0,
                  "stale_all_unknown":stale["proposed_inventory"]["unknown"]==len(labels),
                  "source_recheck":all(impact_status.get(g["id"])=="Recheck" for g in groups),
                  "independent_doc_preserved":bool(independent) and impact_status.get("documentation")=="No declared impact",
                  "unrelated_preserves":all(unstatus.get(g["id"])=="No declared impact" for g in groups),
                  "mission_unknown":repaired["profile"]["claims"]["mission-accuracy"]["status"]=="UNKNOWN",
                  "distinct_change":second_ok}
        summary.update(controls=controls,repair=chosen,source_revision=repaired_rev,protected={"original":suite_before["exit"],"candidate":suite_after["exit"]})
        summary["status"]="CANDIDATE_AWAITING_INDEPENDENT_SEMANTIC_ADJUDICATION" if all(controls.values()) else "CANDIDATE_OR_UNKNOWN"
        dump(out/"summary.json",summary)
        os.chdir(out)
    print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":
    if sys.argv[1]=="--probe": probe_main(Path(sys.argv[2]).resolve(),Path(sys.argv[3]),Path(sys.argv[4]))
    elif sys.argv[1]=="--agent": agent(Path(sys.argv[2]).resolve(),sys.argv[3],Path(sys.argv[4]).resolve())
    else:
        target=Path(sys.argv[3]).resolve()
        main(sys.argv[1],Path(sys.argv[2]).resolve(),target)
        print("FINAL_SUMMARY "+(target/"summary.json").read_text(),flush=True)
