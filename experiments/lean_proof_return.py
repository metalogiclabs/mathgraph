"""Measure reuse of one kernel-checked proof with an explicit source/build boundary."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

FORK = "9de4a496f2f776439136011ff16cc0bcbf95ee2d"
HISTORICAL = "7966a7fafe5499800f14e86019af26c61e82e733"
RELEASE = "2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb"
MODULES = ("Document", "DocBridge")
CORE = "DocumentBoundaryCore"
ABSENCE = "DocumentBoundary.Patched.negativeEvidence"
PRESENCE = "TraceShapeWitness.positiveEvidence"
OBJECT_ROOT = Path(".lake/build/lib/lean")
SOURCES = Path("L4YAML/Proofs/Serialization/TraceOf")
PINS = {
    "Absence.lean": "5a12dac686111400b9b7171350ee925231a05af0a5a40b5e941625011cbedb26",
    "DocumentBoundaryCore.lean": "3e7fef7a893a14966312933612c8c01fecc76fcecb522391a062552b99627f72",
    "Presence.lean": "a40a6af39d5cb7d7f4352a02f71af6ad83e08984ad3a4864ba9d9b67261117b3",
}

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def identity(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()

def save(path, values):
    path.write_text(json.dumps(values, indent=2, sort_keys=True) + "\n")

def main(root, out):
    root, out = root.resolve(), out.resolve()
    out.mkdir()
    positive, opposite = out/"positive", out/"opposite"
    positive.mkdir()
    opposite.mkdir()
    kit = root/".mathgraph/pilots/document-boundary"
    records = {}
    binaries = {n: Path(shutil.which(n)).resolve() for n in ("lake","lean","leanchecker")}
    tool_root = binaries["lean"].parent.parent
    def run(label, cwd, cmd, env=None):
        start = time.monotonic()
        ret = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=1200)
        record = {"exit":ret.returncode, "seconds":round(time.monotonic()-start,4),
                  "output":(ret.stdout+"\n"+ret.stderr).strip()[-9000:],
                  "command":[str(c) for c in cmd]}
        records[label] = record
        save(out/(label+".json"),record)
        print(label, ret.returncode, record["seconds"], record["output"][-320:],flush=True)
        return record
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=root)
    assert git("rev-parse","HEAD").decode().strip() == FORK
    assert git("status","--porcelain")==b""
    def build(label):
        res = run(label,root,[binaries["lake"],"build","+L4YAML.Proofs.Serialization.TraceOf.Converse","+L4YAML.Proofs.Serialization.TraceOf.UniqueFlow"])
        assert res["exit"] == 0, res
    def env(folder):
        return {**os.environ,"LEAN_PATH":os.pathsep.join(map(str,(folder,root/OBJECT_ROOT))),
                "LEAN_SYSROOT":str(tool_root),"LEAN_SRC_PATH":str(root)}
    def compile(label,folder,module):
        return run(label,folder,[binaries["lean"],"-o",module+".olean",module+".lean"],env(folder))
    def check_axioms(res,decl):
        pat=re.escape("'"+decl+"'")+r" depends on axioms: \[([^\]]*)\]"
        matches=re.findall(pat,res["output"])
        assert res["exit"]==0 and len(matches)==1 and set(matches[0].split(", ")) <= {"propext","Classical.choice","Quot.sound"},res
    def replay(label,folder,target):
        from retained_lean_checker import source_replay
        start=time.monotonic()
        result=source_replay(folder,root/OBJECT_ROOT,binaries,target)
        record={"exit":result.returncode,"seconds":round(time.monotonic()-start,4),
                "output":(result.stdout+"\n"+result.stderr).strip()[-1800:],"method":"fresh Lean elaboration and axiom audit"}
        records[label]=record
        save(out/(label+".json"),record)
        print("SOURCE-REPLAY",label,record["exit"],record["seconds"],flush=True)
        return record
    def parts(folder):
        return {p.name:sha(p) for p in sorted(folder.glob("*.olean*"))}
    def scope():
        project=list((root/"L4YAML").rglob("*.lean"))
        project += [root/n for n in ("L4YAML.lean","lakefile.lean","lake-manifest.json","lean-toolchain")]
        project += [kit/"native"/n for n in PINS] + [kit/"check"]
        artifacts=[p for p in (root/OBJECT_ROOT).rglob("*.olean*")
                   if p.is_file() and p.name.endswith((".olean",".olean.private",".olean.server"))]
        assert artifacts and project
        marks=lambda files:{p.relative_to(root).as_posix():sha(p) for p in files}
        tools={n:sha(p) for n,p in binaries.items()}
        tools["libleanshared.so"]=sha(tool_root/"lib/lean/libleanshared.so")
        return {"sources":identity(marks(project)),"local_imports":identity(marks(artifacts)),
                "source_count":len(project),"import_part_count":len(artifacts),
                "toolchain_release":RELEASE,"tools":tools,"proof":parts(positive),
                "case":{"claim":ABSENCE,"expected":"absent","consumer":"TraceOf","input":"&a\n*a"},
                "policy":"local-root-imports/leanchecker-module-replay/v1"}
    for n,mark in PINS.items():
        assert sha(kit/"native"/n)==mark
        for f in [positive,opposite]: shutil.copyfile(kit/"native"/n,f/n)
    repaired={n:(root/SOURCES/(n+".lean")).read_bytes() for n in MODULES}
    historical={n:git("show",f"{HISTORICAL}:{SOURCES}/{n}.lean") for n in MODULES}
    def bodies(values):
        for n,data in values.items():
            (root/SOURCES/(n+"Body.lean")).write_bytes(data)
    for n in MODULES:
        assert not (root/SOURCES/(n+"Body.lean")).exists()
        (root/SOURCES/(n+".lean")).write_text("module\npublic import L4YAML.Proofs.Serialization.TraceOf."+n+"Body\n")
    bodies(repaired)
    build("build-issue")
    assert compile("issue-core",positive,CORE)["exit"]==0
    check_axioms(compile("issue-absence",positive,"Absence"),ABSENCE)
    issued=scope()
    save(out/"issued-scope.json",issued)
    def guarded(label):
        start=time.monotonic()
        current=scope()
        change=[k for k in current if current[k]!=issued[k]]
        status="MISS"
        if not change:
            res=replay(label+"-source-replay",positive,"Absence")
            status="PASS" if res["exit"]==0 and scope()==issued else "UNKNOWN"
        r={"status":status,"different":change,"request":identity(current),"issuance":identity(issued),
           "seconds":round(time.monotonic()-start,4)}
        records[label]=r
        save(out/(label+".json"),r)
        print("GUARD",label,status,change,r["seconds"],flush=True)
        return r
    assert guarded("matched")["status"]=="PASS"

    # Retain the compiled imports that were actually used to check the theorem at issuance.
    # Later the live .lake directory deliberately contains the opposite checkout's objects.
    import shlex
    from retained_lean_checker import binding, object_parts, source_inputs, file_set, build_files, source_replay
    capsule = out.parent/"bound-build"
    inputs, proof_folder = capsule/"imports", capsule/"proof"
    inputs.mkdir(parents=True)
    proof_folder.mkdir()
    for live, retained, inventory in [(root/OBJECT_ROOT, inputs, build_files), (positive, proof_folder, object_parts)]:
        for original in inventory(live):
            destination = retained/original.relative_to(live)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, destination)
        assert file_set(live, inventory(live)) == file_set(retained, inventory(retained))
    for name in PINS:
        shutil.copyfile(positive/name,proof_folder/name)
    tool_paths = {name:str(path) for name,path in binaries.items()}
    tool_paths["libleanshared.so"] = str(tool_root/"lib/lean/libleanshared.so")
    bound = binding(root, capsule, tool_paths)
    save(out/"bound-scope.json", bound)
    save(out/"bound-sources.json", source_inputs(root))
    save(out/"bound-imports.json", file_set(inputs, build_files(inputs)))
    # Run a controlled omission before enrollment and retain the actual Lean diagnostic.
    library_only = out.parent/"olean-imports"
    for src in object_parts(inputs):
        dst=library_only/src.relative_to(inputs)
        dst.parent.mkdir(parents=True,exist_ok=True)
        os.link(src,dst)
    for tag, collection in (("objects-only",library_only),("full-library",inputs)):
        preflight = source_replay(proof_folder,collection,tool_paths,"Absence")
        evidence={"status":preflight.returncode,"diagnostic":(preflight.stdout+"\n"+preflight.stderr).strip()[-1200:],
                  "files":len(build_files(collection))}
        save(out/("preflight-"+tag+".json"),evidence)
        print("PREFLIGHT",tag,json.dumps(evidence),flush=True)
        if tag=="full-library":
            assert preflight.returncode==0,evidence
    # Withhold even an exact source return when a member of the retained build is missing.
    sample = next(path for path in object_parts(inputs) if path.name.endswith(".olean"))
    withdrawn = sample.with_name(sample.name+".withdrawn")
    sample.rename(withdrawn)
    try:
        withheld = binding(root,capsule,tool_paths)
        assert withheld["compiled_imports"]!=bound["compiled_imports"]
        assert withheld["source"]==bound["source"]
        save(out/"retained-withdrawal.json",{"changed":["compiled_imports"],"path":str(sample.relative_to(inputs))})
    finally:
        withdrawn.rename(sample)
    assert binding(root,capsule,tool_paths)==bound
    telemetry = out/"checker-routes.jsonl"
    wrapper = out.parent/"registered-grammar-checker"
    impl = Path(__file__).with_name("retained_lean_checker.py").read_text()
    wrapper.write_text("#!"+sys.executable+"\n"+impl+
        "\nif __name__ == '__main__':\n    sys.exit(execute("+", ".join(map(repr,
        (bound,str(capsule),tool_paths,str(telemetry))))+"))\n")
    wrapper.chmod(0o755)
    cid = "bare-second-document"
    manifest = root/".mathgraph/claim-dependencies.json"
    save(manifest, {"version":1, "claims":{cid:"No complete annotated trace for the enrolled input"},
        "routes":[{"conclusion":cid,"inputs":["L4YAML/","L4YAML.lean","lean-toolchain",
            "lakefile.lean","lake-manifest.json",".mathgraph/pilots/document-boundary/native/",
            ".mathgraph/pilots/document-boundary/check"]}]})
    state = out.parent/"editor-state"
    cli = [sys.executable,"-I","-m","mathgraph_check.codex_hook"]
    def invoke(args, *, payload=None):
        return subprocess.run(args,cwd=root,text=True,capture_output=True,
            input=None if payload is None else json.dumps(payload),timeout=400)
    adopted = invoke(cli+["adopt","--state",str(state),"--root",str(root),"--checker",str(wrapper),"--timeout","300"])
    if adopted.returncode:
        print("CHECKER DIAGNOSTICS",telemetry.read_text()[-1600:] if telemetry.exists() else "no checker telemetry",flush=True)
    assert adopted.returncode==0,(adopted.stdout[-700:],adopted.stderr[-1800:])
    installed = invoke(cli+["install","--state",str(state),"--agent","codex","--defer","--require-pass"])
    assert installed.returncode==0,(installed.stdout,installed.stderr)
    command = shlex.split(json.loads(installed.stdout)["handler"]["hooks"][0]["command"])
    session = "retained-proof-return"
    event = {"session_id":session,"hook_event_name":"PostToolUse","cwd":str(root),"tool_name":"apply_patch"}
    def edited(label, expected, mode):
        started = time.monotonic()
        callback = invoke(command,payload=event)
        notified = round(time.monotonic()-started,4)
        assert callback.returncode==0,(callback.stdout,callback.stderr)
        note=json.loads(callback.stdout)["hookSpecificOutput"]["additionalContext"]
        assert "PENDING" in note,note
        deadline = started+325
        while time.monotonic()<deadline:
            reply = invoke(cli+["status","--state",str(state),"--session",session])
            receipt = json.loads(reply.stdout)
            result = receipt.get("results",{}).get(cid,{})
            if result.get("status") in ("PASS","FAIL","UNKNOWN"):
                break
            time.sleep(0.5)
        else:
            raise AssertionError("deferred verdict timed out for "+label)
        routes = [json.loads(line) for line in telemetry.read_text().splitlines()]
        data={"notification_seconds":notified,"end_to_end_seconds":round(time.monotonic()-started,4),
              "receipt":receipt,"notification":note,"route":routes[-1]}
        save(out/(label+".json"),data)
        assert result["status"]==expected and routes[-1]["mode"]==mode,data
        assert result.get("expected")=="absent" and result.get("observed")==("absent" if expected=="PASS" else "present"),result
        return {k:v for k,v in data.items() if k not in ("receipt","notification")} | {"status":result["status"]}

    toolchain_file=root/"lean-toolchain"
    original_pin=toolchain_file.read_bytes()
    try:
        toolchain_file.write_text("leanprover/lean4:v4.35.0\n")
        assert guarded("changed-toolchain-pin")["status"]=="MISS"
    finally: toolchain_file.write_bytes(original_pin)
    bodies(historical)
    # Existing objects still describe the repaired grammar at this intermediate point.
    assert replay("stale-objects-only",positive,"Absence")["exit"]==0
    assert guarded("changed-source-before-build")["status"]=="MISS"
    build("build-historical")
    assert guarded("changed-source-after-build")["status"]=="MISS"
    failed=replay("historical-source-replay",positive,"Absence")
    assert failed["exit"]!=0,failed
    assert compile("opposite-core",opposite,CORE)["exit"]==0
    check_axioms(compile("opposite-presence",opposite,"Presence"),PRESENCE)
    assert replay("opposite-source-replay",opposite,"Presence")["exit"]==0
    historical_feedback=edited("historical-editor","FAIL","native-fallback")
    historical_objects=scope()["local_imports"]
    bodies(repaired)
    assert guarded("returned-source-before-build")["status"]=="MISS"
    restored_feedback=edited("restored-editor","PASS","retained-source-replay")
    assert scope()["local_imports"]==historical_objects and historical_objects!=issued["local_imports"]
    build("build-return")
    result=guarded("returned-source-after-build")
    # If build identities fail to return, withhold reuse and retain the miss in the receipt.
    assert replay("returned-raw-replay",positive,"Absence")["exit"]==0
    # A missing certificate is an unavailable reuse route.
    obj=positive/"Absence.olean"
    retired=positive/"saved-proof.bin"
    obj.rename(retired)
    try: assert guarded("missing-proof")["status"]=="MISS"
    finally: retired.rename(obj)
    summary={"historical_editor":historical_feedback,"restored_editor":restored_feedback,
             "method":"fresh source elaboration and axiom audit against retained imports",
             "historical_live_objects_unchanged_during_restored_pass":True,"source_only":records["changed-source-before-build"],"matching":records["matched"],
             "stale_objects_source_replay_exit":records["stale-objects-only"]["exit"],
             "historical_source_replay_exit":failed["exit"],"historical_source_replay_diagnostic":failed["output"][-650:],
             "opposite_native_exit":records["opposite-presence"]["exit"],
             "return_before_build":records["returned-source-before-build"],"return_after_build":result,
             "missing_proof":records["missing-proof"],"changed_toolchain_pin":records["changed-toolchain-pin"],
             "returned_source_replay_seconds":records["returned-raw-replay"]["seconds"],"issue_compiler_seconds":round(records["issue-core"]["seconds"]+records["issue-absence"]["seconds"],4),
             "issue_build_seconds":records["build-issue"]["seconds"],"return_build_seconds":records["build-return"]["seconds"]}
    save(out/"summary.json",summary)
    print("PROOF_RETURN="+json.dumps(summary,sort_keys=True),flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
