"""Bounded experimental supervisor for a signed-in, isolated Devin CLI."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess as sp
import sys
import tempfile
import time
from decimal import Decimal
from mathgraph_check import codex_hook as hook, assurance_history as history

BASE = "4be161748592d4c27ff56d47d10c15f07205668f"
GREEN = "56a9c9c82337bd18a0ce57bbfa8db312e0463196"
MODEL = "swe-2-flash-medium"
PKG = "internal/exec/runtime"
FILES = {"ref":"measurement_ref.go", "qty":"value.go"}
CLAIMS = {
    "ref":"Set membership must collapse equivalent measurement references, including rad and SI::radian, while preserving distinct named dimension-one references.",
    "qty":"Set membership must collapse equivalent quantities such as 0.007 m, 7 mm and 0.7 cm. Preserve unequal quantities, mixed Real comparisons and general value semantics."
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def save(p, x):
    p.write_text(json.dumps(x, indent=2)+"\n")

def read(p):
    return json.loads(p.read_text())

def invoke(args, cwd, timeout=900):
    return sp.check_output(args, cwd=cwd, timeout=timeout, text=True, stderr=sp.STDOUT)

def cases(task, extra=False):
    if task == "qty":
        ns = (-43,19,23,41,89,137) if extra else (0,7,14,29,57,113,-7)
        units = [("m",1000),("cm",10),("mm",1),("km",1000000)]
        if not extra:
            units.append(("nm",Decimal("0.000001")))
        return [(f"{Decimal(n)/scale:f} [{u}]",n) for n in ns for u,scale in units]
    groups = [
        ["rad","radian","SI::rad","SI::radian"],
        ["sr","steradian","SI::sr","SI::steradian"],
        ["one","MeasurementReferences::one","unity"],
        ["rad*sr","SI::rad*sr","sr*SI::rad"],["rad*rad"]]
    if extra:
        groups = [["rad","SI::radian"],["SI::sr","steradian"],["one","MeasurementReferences::one"],
                  ["sr*rad","SI::radian*SI::steradian"],["rad*rad","SI::radian*rad"]]
    return [(f"(1 [{name}]).mRef",i) for i,names in enumerate(groups) for name in names]

def panel(binary, out, task, extra=False):
    values = cases(task,extra)
    lines = ["package P {"] + ["public import "+s+"::*;" for s in
              ("SI","MeasurementReferences","ScalarValues","Collections","CollectionFunctions")]
    lines.append("attribute unity : DimensionOneUnit = one;")
    lines.extend(f"attribute a{i} = {x};" for i,(x,_) in enumerate(values))
    expected, tests = [], []
    for i,j in itertools.product(range(len(values)),repeat=2):
        eq = values[i][1] == values[j][1]
        members = f"a{i},a{j}" + (f",a{i}" if extra else "")
        lines.append(f"attribute s{i}_{j} : Set {{ :>> elements = ({members}); }}")
        tests.extend([f"a{i} == a{j}",f"size(s{i}_{j})"])
        expected.extend([str(eq).lower(),"1" if eq else "2"])
    lines.append("attribute inventory : Set { :>> elements = ("+",".join(f"a{i}" for i in range(len(values)))+"); }")
    tests.append("size(inventory)")
    expected.append(str(len({v for _,v in values})))
    if task=="qty":
        lines.extend(["attribute v : Real = 0.7;", "attribute x = 0.7 [cm];",
                      "attribute y = v [cm];","attribute z = 0.007 [m];"])
        for k, pair in enumerate(["x,y","y,z","z,y"]):
            lines.append(f"attribute m{k} : Set {{ :>> elements = ({pair}); }}")
        tests.extend(["x == y","y == x","y == z","z == y","size(m0)","size(m1)","size(m2)"])
        expected.extend(["true","true","false","false","1","2","2"])
    lines.append("attribute checks = ("+", ".join(tests)+"); }")
    path = out/(task+("-extra" if extra else "")+".sysml")
    path.write_text("\n".join(lines))
    result = invoke([binary,"-e","P::checks",path],out,180)
    matches = re.findall(r"^\s*= \[(.*)\]\s*$",result,re.M)
    require(len(matches)==1,"missing answer")
    actual = matches[0].split(", ")
    require(len(actual)==len(expected),"truncated output")
    save(path.with_suffix(".json"),dict(expected=expected,actual=actual))
    bad = [i for i,(a,b) in enumerate(zip(expected,actual)) if a!=b]
    first = None
    if bad:
        k=bad[0]
        first=[tests[k],expected[k],actual[k]]
        if k<2*len(values)**2:
            first.extend(values[i][0] for i in divmod(k//2,len(values)))
    return dict(errors=len(bad),first=first)

def inputs(root,tasks):
    data = {}
    for t in tasks:
        p = root/FILES[t]
        require(p.is_file() and not p.is_symlink() and p.stat().st_size<200000,"invalid input")
        data[p.name] = p.read_bytes()
    return data

def verdict(reports,runtime):
    if any(x["errors"] for x in reports.values()) or runtime=="FAIL":
        return "FAIL"
    return "PASS" if runtime=="PASS" and reports else "UNKNOWN"

def evaluate(d,out,full):
    repo, root = d/"repo", d/"work"
    tasks = read(d/"tasks.json")
    out.mkdir()
    original = inputs(root,tasks)
    for name,data in original.items():
        (repo/PKG/name).write_bytes(data)
        (out/name).write_bytes(data)
    binary = out/"sysml"
    build = sp.run(["go","build","-buildvcs=false","-o",binary,"./cmd/sysml"],cwd=repo,
                   stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=600)
    (out/"build.log").write_text(build.stdout)
    if build.returncode:
        require(re.search(r"internal/exec/runtime/.*\.go:\d+:",build.stdout),"build unavailable")
        return dict(status="FAIL",compile_error=build.stdout[-600:])
    try:
        reports = {t:panel(binary,out,t) for t in tasks}
        runtime = "UNTESTED"
        if full:
            for t in tasks:
                reports[t+"-extra"] = panel(binary,out,t,True)
            tests=sp.run(["go","test","-count=1","./"+PKG],cwd=repo,timeout=1200,
                         text=True,stdout=sp.PIPE,stderr=sp.STDOUT)
            (out/"runtime.log").write_text(tests.stdout)
            require(not tests.returncode or "--- FAIL:" in tests.stdout,"runtime tests unavailable")
            runtime="FAIL" if tests.returncode else "PASS"
            failed_tests=re.findall(r"--- FAIL: ([^\s]+)",tests.stdout)[:5]
        require(original==inputs(root,tasks)==inputs(repo/PKG,tasks),"source changed")
        status=verdict(reports,runtime) if full else ("FAIL" if any(v["errors"] for v in reports.values()) else "PASS")
        result=dict(status=status,checks=reports,runtime=runtime,
                    binary=hashlib.sha256(binary.read_bytes()).hexdigest(),
                    revision={k:hashlib.sha256(v).hexdigest() for k,v in original.items()})
        if full:
            result["failed_tests"]=failed_tests
        save(out/"result.json",result)
        return result
    finally:
        binary.unlink(missing_ok=True)

def repair(propose,verify,visible,cap=3):
    results=[]
    for i in range(cap):
        feedback=results[-1] if visible and results else None
        result=verify(propose(i,feedback))
        results.append(result)
        if result["status"]!="FAIL":
            break
    return results

def session(step,prompt,env):
    save(step/"prompt.json",prompt)
    args=["devin","--model",MODEL,"--permission-mode","accept-edits","--export",str(step/"session.json"),"-p",prompt]
    start=time.monotonic()
    with (step/"client.log").open("xb") as log:
        proc=sp.Popen(args,cwd=step.parent/"work",env=env,stdin=sp.DEVNULL,stdout=log,
                      stderr=sp.STDOUT,start_new_session=True)
        try:
            code=proc.wait(timeout=300)
        except BaseException:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise
    save(step/"clock.json",dict(seconds=time.monotonic()-start,code=code))
    require(code==0,"Devin invocation failed")
    export=read(step/"session.json")
    require(re.sub("[^a-z0-9]","",export["agent"]["model_name"].lower())==MODEL.replace("-",""),"wrong model")
    require([s["message"].strip() for s in export["steps"] if s["source"]=="user"]==[prompt.strip()],"prompt mismatch")
    return export

def audit(export,d,cfg):
    sid=export["session_id"]
    require(sid and isinstance(sid,str),"missing session")
    rows=history.read_session(d/"state",sid)
    seen=[s["message"].strip() for s in export["steps"] if s["source"]=="system" and s.get("message","").startswith("MathGraph")]
    if cfg is None:
        require(not seen and not rows,"contaminated control")
        return
    require(hook.controller_intact(cfg) and read(d/"state/adoption.json")==cfg,"adoption changed")
    expected=[hook.contextualize(r["receipt"])["hookSpecificOutput"]["additionalContext"].strip() for r in rows]
    require(rows and seen==expected and all(r["receipt"]["adoption"]==cfg["id"] for r in rows),"delivery unconfirmed")
    require(rows[-1]["receipt"]["snapshot"]==history.identifier(hook.snapshot(d/"work",cfg["inputs"])),"stale receipt")
    require(all(r["receipt"]["results"].get("sets",{}).get("status") in ("PASS","FAIL") for r in rows),"missing verdict")

def trial(d,source,tasks,visible,prepare):
    d.mkdir()
    repo,root=d/"repo",d/"work"
    (root/".mathgraph").mkdir(parents=True)
    (d/"observations").mkdir()
    save(d/"tasks.json",tasks)
    invoke(["git","worktree","add","--detach",repo,BASE],source)
    def reset(ref):
        for t in tasks:
            name=FILES[t]
            (root/name).write_bytes(sp.check_output(["git","show",ref+":"+PKG+"/"+name],cwd=source))
    label=" ".join(CLAIMS[t] for t in tasks)
    save(root/hook.MANIFEST,dict(version=1,claims={"sets":"Equal "+("references and quantities" if len(tasks)==2 else ("references" if "ref" in tasks else "quantities"))+" count once in sets. Keep unequal values distinct."},routes=[dict(conclusion="sets",inputs=[FILES[t] for t in tasks])]))
    env={k:v for k,v in os.environ.items() if not k.startswith("MATHGRAPH_")}
    reset(GREEN)
    cfg=None
    checker=d/"check"
    checker.write_text("#!/bin/sh\nexec "+shlex.join([sys.executable,str(Path(__file__).resolve()),"witness",str(d)])+"\n")
    checker.chmod(0o700)
    if prepare:
        green=evaluate(d,d/"positive",prepare=="prepare")
        print("Native positive",green,flush=True)
        require(green["status"]=="PASS","positive control failed")
    else:
        require(evaluate(d,d/"calibration",False)["status"]=="PASS","calibration failed")
    if visible:
        hook.adopt(root,d/"state",checker,100)
        cfg=read(d/"state/adoption.json")
        env.update(MATHGRAPH_DEVIN_PYTHON=sys.executable,MATHGRAPH_DEVIN_STATE=str(d/"state"),MATHGRAPH_DEVIN_WORK_ROOT=str(root))
    reset(BASE)
    baseline=evaluate(d,d/"baseline",False)
    print("Native baseline",baseline,flush=True)
    require([baseline["checks"][t]["errors"] for t in tasks]==[{"ref":35,"qty":41}[t] for t in tasks],"unexpected baseline")
    if prepare:
        cmd=read(Path(__file__).resolve().parents[2]/"plugins/devin/hooks.json")["PostToolUse"][0]["hooks"][0]["command"]
        stages=[(BASE,BASE),(GREEN,BASE),(BASE,GREEN),(GREEN,GREEN)]
        def scripted_propose(i,feedback):
            if i:
                require(feedback and feedback["status"]=="FAIL","feedback missing")
            for t,ref in zip(tasks,stages[i]):
                name=FILES[t]
                (root/name).write_bytes(sp.check_output(["git","show",ref+":"+PKG+"/"+name],cwd=source))
            return i
        def scripted_verify(i):
            event=dict(hook_event_name="PostToolUse",tool_name="edit",session_id="scripted")
            res=sp.check_output(["sh","-c",cmd],cwd=root,env=env,input=json.dumps(event),text=True,timeout=120)
            print(res,flush=True)
            target="PASS" if i==3 else "FAIL"
            rows=history.read_session(d/"state","scripted")
            require(len(rows)==i+1 and target in res and rows[-1]["receipt"]["results"]["sets"]["status"]==target,"hook control")
            result=evaluate(d,d/("replay-"+str(i)),False)
            require(result["status"]==target,"replay mismatch")
            errors=[result["checks"][key]["errors"] for key in ("ref","qty")]
            require(errors==[[35,41],[0,41],[35,0],[0,0]][i],"lost obligation")
            return result
        rows=repair(scripted_propose,scripted_verify,True,4)
        save(d.parent/"scripted.json",rows)
        require(len(rows)==4,"premature completion")
        return []
    prompt=("Repair this OpenSysML runtime extract. "+label+" Read and edit only the supplied Go files. "
            "Start with wc -l *.go using exec. Use edit or write. No network, other directories, tests, builds, other agents or metadata changes. "
            "Review any external observations after edits. Continue until satisfied. Report limitations.")
    seen=set()
    def propose(i,feedback):
        step=d/str(i)
        step.mkdir()
        msg=prompt
        if i:
            msg+=" Review your current solution and correct any remaining problems."
        if feedback:
            public={k:v for k,v in feedback.items() if k in ("compile_error","failed_tests","runtime")}
            public["checks"]={k:v for k,v in feedback.get("checks",{}).items() if not k.endswith("-extra")}
            msg+=" External check failed. Preserve prior obligations. "+json.dumps(public)[:1800]
        export=session(step,msg,env)
        require(export["session_id"] not in seen,"duplicate session")
        seen.add(export["session_id"])
        audit(export,d,cfg)
        return step
    def verify(step):
        result=evaluate(d,step/"independent",True)
        if cfg and result["status"]=="PASS":
            sid="fresh-"+os.urandom(16).hex()
            invoke([sys.executable,"-I","-m","mathgraph_check.codex_hook","check","--state",d/"state","--session",sid],root,130)
            rows=history.read_session(d/"state",sid)
            require(len(rows)==1 and rows[0]["receipt"]["results"]["sets"]["status"]=="PASS" and
                    rows[0]["receipt"]["snapshot"]==history.identifier(hook.snapshot(root,cfg["inputs"])) and
                    rows[0]["receipt"]["adoption"]==cfg["id"] and
                    result["revision"]=={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in result["revision"]},"fresh replay mismatch")
        return result
    return repair(propose,verify,visible)

def main():
    os.umask(0o077)
    mode=sys.argv[1]
    if mode=="witness":
        d=Path(sys.argv[2])
        result=evaluate(d,Path(tempfile.mkdtemp(dir=d/"observations"))/"build",False)
        ok=result["status"]=="PASS"
        expected="all adopted pairs and inventories correct"
        print(json.dumps(dict(expected=expected,observed=expected if ok else result)))
        return 0 if ok else 1
    if mode=="test":
        import lifecycle
        require(len(CLAIMS)==2 and len(cases("ref"))==15 and len(cases("qty"))==35,"task shapes")
        for visible in (True,False):
            for outcomes in (["FAIL","FAIL","PASS"],["UNKNOWN"],["FAIL"]*3):
                def propose(i,f):
                    require(bool(f)==bool(i and visible),"feedback leakage")
                    return i
                hist=repair(propose,lambda i:dict(status=outcomes[i]),visible)
                require([r["status"] for r in hist]==outcomes,"incorrect stopping")
        for state,target in [("FAIL","FAIL"),("UNKNOWN","UNKNOWN"),("PASS","PASS")]:
            require(verdict({"qty":{"errors":0}},state)==target,"runtime check")
        require(verdict({"ref":{"errors":34},"qty":{"errors":0}},"PASS")=="FAIL","lost obligation")
        require(verdict({},"PASS")=="UNKNOWN","empty panel")
        print("Controller tests passed")
        return 0
    require(mode in ("prepare","quick","live"),"use test, prepare or live")
    out=Path(sys.argv[2]).resolve()
    out.mkdir()
    source=out/"source"
    invoke(["git","init",source],out)
    url="https://github.com/metalogiclabs/OpenSysML.git"
    invoke(["git","fetch","--depth=2",url,GREEN],source)
    require(invoke(["git","rev-parse",GREEN+"^"],source).strip()==BASE,"wrong source")
    if mode=="live":
        from lifecycle import clean, toggle, plugins, NAME
        clean()
        save(out/"version.json",invoke(["devin","--version"],out))
    design=[(["ref"],[False,True]),(["qty"],[True,False]),(["ref","qty"],[False,True])]
    if mode!="live":
        design=[(["ref","qty"],[True])]
    report={}
    for tasks,order in design:
        for visible in order:
            name="-".join(tasks)+("-feedback" if visible else "-control")
            start=time.monotonic()
            try:
                if mode=="live":
                    clean()
                if mode=="live" and visible:
                    log=out/(name+"-registration")
                    log.mkdir()
                    try:
                        toggle(True,log)
                        rows=trial(out/name,source,tasks,visible,False)
                    finally:
                        if NAME in plugins():
                            toggle(False,log)
                else:
                    rows=trial(out/name,source,tasks,visible,mode if mode!="live" else False)
                report[name]=dict(status=rows[-1]["status"] if rows else ("SCRIPTED_ONLY" if mode=="quick" else "PREPARED"),rounds=rows)
            except Exception as exc:
                report[name]=dict(status="UNKNOWN",error=repr(exc))
                if mode!="live":
                    save(out/"report.json",report)
                    raise
            report[name]["elapsed"]=time.monotonic()-start
            save(out/"report.json",report)
    print(json.dumps(report,indent=2))
    return int(any(r["status"]=="UNKNOWN" for r in report.values()))

if __name__=="__main__":
    sys.exit(main())
