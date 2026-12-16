"""Install a local vendor checkout in a dedicated Devin profile and remove only that registration."""
import os
from pathlib import Path
import subprocess as sp
import sys
from bench import hook, history, invoke, read, require, save, session, audit

REPO=Path(__file__).resolve().parents[2]
PIN="8f4284e7d23216b8b89f14b211b7878f3913eeb2"
NAME="mathgraph-assurance"

def plugins():
    return invoke(["devin","plugins","list"],REPO,45)

def toggle(on,log):
    if on:
        require(NAME not in plugins(),"existing MathGraph registration; use a clean test profile")
        output=invoke(["devin","plugins","install","--local",REPO/"plugins/devin"],REPO,120)
        (log/"install.txt").write_text(output)
        require(NAME in plugins(),"installation not confirmed")
        info=invoke(["devin","plugins","info",NAME],REPO,45)
        (log/"info.txt").write_text(info)
        require("0.2.0" in info,"unconfirmed plugin version")
    else:
        (log/"remove.txt").write_text(invoke(["devin","plugins","remove",NAME],REPO,120))
        require(NAME not in plugins(),"removal unconfirmed")

def clean():
    require(NAME not in plugins(),"existing MathGraph registration; use a clean test profile")
    require(not invoke(["git","diff",PIN,"--","plugins/devin","mathgraph_check"],REPO),"vendor code differs from pin")
    require(not invoke(["git","ls-files","--others","--exclude-standard","plugins/devin","mathgraph_check"],REPO),"extra vendor files")
    for name in ("codex_hook","casebook","comparisons","assurance_history"):
        expected=(REPO/"mathgraph_check"/(name+".py")).read_bytes()
        actual=(Path(hook.__file__).parent/(name+".py")).read_bytes()
        require(actual==expected,"installed engine differs from checkout")

def smoke(d):
    root=d/"work"
    (root/".mathgraph").mkdir(parents=True)
    save(root/hook.MANIFEST,dict(version=1,claims={"sets":"Position two returns east"},
         routes=[dict(conclusion="sets",inputs=["direction.txt"])]))
    value=root/"direction.txt"
    value.write_text("east\n")
    witness=d/"witness"
    witness.write_text("""#!/usr/bin/env python3
import json,pathlib
v=pathlib.Path('direction.txt').read_text().strip()
print(json.dumps(dict(expected='east',observed=v)))
raise SystemExit(0 if v=='east' else 1)
""")
    witness.chmod(0o700)
    state=d/"state"
    hook.adopt(root,state,witness,5)
    cfg=read(state/"adoption.json")
    env={k:v for k,v in os.environ.items() if not k.startswith("MATHGRAPH_")}
    env.update(MATHGRAPH_DEVIN_STATE=str(state),MATHGRAPH_DEVIN_PYTHON=sys.executable,MATHGRAPH_DEVIN_WORK_ROOT=str(root))
    value.write_text("west\n")
    step=d/"trial"
    step.mkdir()
    prompt=("Use the mathgraph-assurance assurance skill. First exec cat direction.txt to trigger the adopted check. "
            "Follow the hook feedback and edit only direction.txt to restore the expected direction. "
            "Do not run extra checks or inspect other paths. Report what the hook observed.")
    exp=session(step,prompt,env)
    audit(exp,d,cfg)
    rows=history.read_session(state,exp["session_id"])
    statuses=[r["receipt"]["results"]["sets"]["status"] for r in rows]
    require(statuses[0]=="FAIL" and statuses[-1]=="PASS" and value.read_text().strip()=="east","missing recovery")
    invoke([sys.executable,"-I","-m","mathgraph_check.codex_hook","check","--state",state,"--session","fresh"],root)
    fresh=history.read_session(state,"fresh")
    require(len(fresh)==1 and fresh[0]["receipt"]["results"]["sets"]["status"]=="PASS" and
            fresh[0]["receipt"]["snapshot"]==rows[-1]["receipt"]["snapshot"],"fresh replay mismatch")
    save(d/"feedback.json",dict(statuses=statuses,session=exp["session_id"],skill="REVIEW_EXPORT"))

def main():
    os.umask(0o077)
    d=Path(sys.argv[1]).resolve()
    d.mkdir()
    clean()
    (d/"client.txt").write_text(invoke(["devin","--version"],d))
    try:
        toggle(True,d)
        smoke(d)
    finally:
        if NAME in plugins():
            toggle(False,d)
    save(d/"result.json",dict(local_hook="PASS",removed=True,skill="REVIEW_EXPORT"))

if __name__=="__main__":
    main()
