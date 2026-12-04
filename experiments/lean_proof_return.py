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
    def kernel(label,folder,target):
        return run(label,folder,[binaries["leanchecker"],"--verbose",CORE,target],env(folder))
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
            res=kernel(label+"-kernel",positive,"Absence")
            status="PASS" if res["exit"]==0 and scope()==issued else "UNKNOWN"
        r={"status":status,"different":change,"request":identity(current),"issuance":identity(issued),
           "seconds":round(time.monotonic()-start,4)}
        records[label]=r
        save(out/(label+".json"),r)
        print("GUARD",label,status,change,r["seconds"],flush=True)
        return r
    assert guarded("matched")["status"]=="PASS"
    toolchain_file=root/"lean-toolchain"
    original_pin=toolchain_file.read_bytes()
    try:
        toolchain_file.write_text("leanprover/lean4:v4.35.0\n")
        assert guarded("changed-toolchain-pin")["status"]=="MISS"
    finally: toolchain_file.write_bytes(original_pin)
    bodies(historical)
    # Existing objects still describe the repaired grammar at this intermediate point.
    assert kernel("stale-objects-only",positive,"Absence")["exit"]==0
    assert guarded("changed-source-before-build")["status"]=="MISS"
    build("build-historical")
    assert guarded("changed-source-after-build")["status"]=="MISS"
    failed=kernel("historical-kernel",positive,"Absence")
    assert compile("opposite-core",opposite,CORE)["exit"]==0
    check_axioms(compile("opposite-presence",opposite,"Presence"),PRESENCE)
    assert kernel("opposite-kernel",opposite,"Presence")["exit"]==0
    bodies(repaired)
    assert guarded("returned-source-before-build")["status"]=="MISS"
    build("build-return")
    result=guarded("returned-source-after-build")
    # If build identities fail to return, withhold reuse and retain the miss in the receipt.
    assert kernel("returned-raw-replay",positive,"Absence")["exit"]==0
    # A missing certificate is an unavailable reuse route.
    obj=positive/"Absence.olean"
    retired=positive/"saved-proof.bin"
    obj.rename(retired)
    try: assert guarded("missing-proof")["status"]=="MISS"
    finally: retired.rename(obj)
    summary={"source_only":records["changed-source-before-build"],"matching":records["matched"],
             "stale_objects_kernel_exit":records["stale-objects-only"]["exit"],
             "historical_kernel_exit":failed["exit"],"historical_kernel_diagnostic":failed["output"][-650:],
             "opposite_native_exit":records["opposite-presence"]["exit"],
             "return_before_build":records["returned-source-before-build"],"return_after_build":result,
             "missing_proof":records["missing-proof"],"changed_toolchain_pin":records["changed-toolchain-pin"],
             "returned_module_replay_seconds":records["returned-raw-replay"]["seconds"],"issue_compiler_seconds":round(records["issue-core"]["seconds"]+records["issue-absence"]["seconds"],4),
             "issue_build_seconds":records["build-issue"]["seconds"],"return_build_seconds":records["build-return"]["seconds"]}
    save(out/"summary.json",summary)
    print("PROOF_RETURN="+json.dumps(summary,sort_keys=True),flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
