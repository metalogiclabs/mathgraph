"""Pinned source-to-build reuse adapter for the L4YAML fork's pure Lean grammar claim.

The enrollment script copies this implementation and the issued identity into one
checker file. The feature branch's normal MathGraph enrollment fingerprints that file.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import re
import tempfile

CLAIM = "bare-second-document"
CASE = {"consumer": "TraceOf", "input": "&a\n*a"}
NATIVE = Path(".mathgraph/pilots/document-boundary")
RELEASE_PIN = "2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb"

def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def object_parts(directory):
    return sorted(p for p in directory.rglob("*.olean*")
                  if p.is_file() and p.name.endswith((".olean", ".olean.server", ".olean.private")))


def build_files(directory):
    """Keep the full Lean library tree, including IR needed during elaboration."""
    return sorted(p for p in directory.rglob("*") if p.is_file())

def file_set(directory, files):
    if not files:
        raise ValueError("empty input set")
    result = {}
    for path in files:
        if path.resolve() != path or not path.is_file():
            raise ValueError("a measured input is unavailable")
        result[path.relative_to(directory).as_posix()] = file_hash(path)
    return result

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def source_inputs(root):
    files = list((root/"L4YAML").rglob("*.lean"))
    files += [root/n for n in ("L4YAML.lean", "lakefile.lean", "lake-manifest.json", "lean-toolchain")]
    files += [root/NATIVE/"check"] + list((root/NATIVE/"native").glob("*.lean"))
    return file_set(root, files)

def source_replay(proofs, imports, tools, target):
    """Re-elaborate the reviewed theorem and audit its declared axiom profile."""
    declarations = {"Absence":"DocumentBoundary.Patched.negativeEvidence",
                    "Presence":"TraceShapeWitness.positiveEvidence"}
    lean = Path(tools["lean"])
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        env = {**os.environ,"LEAN_PATH":os.pathsep.join(map(str,(work,imports))),
               "LEAN_SYSROOT":str(lean.parent.parent)}
        for module in ("DocumentBoundaryCore",target):
            name = module+".lean"
            shutil.copyfile(proofs/name,work/name)
            run = subprocess.run([lean,"-o",module+".olean",name],cwd=work,env=env,
                                 capture_output=True,text=True,timeout=210)
            if run.returncode:
                return run
        pattern = re.escape("'"+declarations[target]+"'")+r" depends on axioms: \[([^\]]*)\]"
        matches = re.findall(pattern,run.stdout)
        if len(matches)!=1 or {x.strip() for x in matches[0].split(",") if x.strip()} - {"propext","Classical.choice","Quot.sound"}:
            return subprocess.CompletedProcess(run.args,2,run.stdout,"missing or unapproved axiom report")
        return run

def binding(root, capsule, tools):
    return {"claim":CLAIM, "case":CASE, "expected":"absent",
            "source":fingerprint(source_inputs(root)),
            "compiled_imports":fingerprint(file_set(capsule/"imports", build_files(capsule/"imports"))),
            "proof":file_set(capsule/"proof",object_parts(capsule/"proof")+sorted((capsule/"proof").glob("*.lean"))),
            "runtime":{n:file_hash(Path(p)) for n,p in tools.items()},
            "release_sha256":RELEASE_PIN, "policy":"retained-build-source-replay-v2"}

def execute(issued, capsule_arg, tools, telemetry):
    if sys.argv[1:] != [CLAIM]:
        return 2
    root, capsule = Path.cwd().resolve(), Path(capsule_arg).resolve()
    started=time.monotonic()
    def record(mode, info):
        with Path(telemetry).open("a") as stream:
            stream.write(json.dumps({"mode":mode, "seconds":round(time.monotonic()-started,4), **info})+"\n")
    try:
        current=binding(root,capsule,tools)
    except (ValueError,OSError):
        current={}
    mismatch=sorted(k for k in issued if current.get(k)!=issued[k])
    if not mismatch:
        checked=source_replay(capsule/"proof",capsule/"imports",tools,"Absence")
        if checked.returncode==0 and binding(root,capsule,tools)==issued:
            record("retained-source-replay",{"compiler_exit":0,"identity":fingerprint(issued)})
            print(json.dumps({"case":CASE,"expected":"absent","observed":"absent"}))
            return 0
        record("replay-unavailable",{"kernel_exit":checked.returncode})
        return 2
    # MathGraph must still diagnose an actual regression when the retained proof is ineligible.
    native=subprocess.run([root/NATIVE/"check",CLAIM],cwd=root,capture_output=True,text=True,timeout=270)
    record("native-fallback",{"different":mismatch,"native_exit":native.returncode})
    sys.stdout.write(native.stdout)
    sys.stderr.write(native.stderr)
    return native.returncode
