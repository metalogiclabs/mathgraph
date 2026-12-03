"""An identical passive source recorder fronts each treatment's PostToolUse output."""
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import fcntl

private=Path(sys.argv[1])
cfg=json.loads((private/"condition.json").read_text())
event=json.load(sys.stdin)
project=Path(cfg["project"])
target=project/"consumer.py"
if not target.exists():
    print("{}")
    sys.exit(0)
source=target.read_bytes()
if len(source)>65536:
    raise ValueError("trial file too large to snapshot")
mark=hashlib.sha256(source).hexdigest()
matched=bool(re.fullmatch(cfg["matcher"],event.get("tool_name","")))
with (private/"observer.lock").open("a") as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    last=private/"last"
    changed=last.read_text()!=mark
    response={}
    if cfg["arm"]=="mathgraph" and matched:
        res=subprocess.run(shlex.split(cfg["registered_command"]),input=json.dumps(event),capture_output=True,text=True,cwd=project,timeout=30,check=True)
        response=json.loads(res.stdout)
    if cfg["arm"]=="raw" and matched and changed:
        res=subprocess.run([str(project/"test")],capture_output=True,text=True,timeout=15,cwd=project)
        status={0:"PASS",1:"FAIL"}.get(res.returncode,"UNKNOWN")
        response={"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"Automatic public test "+status+". "+res.stdout.strip()}}
    now=time.time_ns()
    if changed or response:
        with (private/"observations.jsonl").open("a") as f:
            f.write(json.dumps({"at_ns":now,"tool":event.get("tool_name"),"source_sha256":mark,"source":source.decode(errors="replace"),"changed":changed,"matched":matched,"returned":response})+"\n")
    last.write_text(mark)
print(json.dumps(response))
