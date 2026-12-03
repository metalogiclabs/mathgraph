"""Prepare a matched editor workspace and export only experiment observations."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time

from mathgraph_check import codex_hook as mg, assurance_history

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ["TRIAL_AREA"])
PROJECT = BASE / "subject"
PRIVATE = BASE / "evaluator"
STATE = PRIVATE / "adoption"
MODEL = "gpt-5.5"
REGISTRY = ".codex/hooks.json"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def store(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def footprint():
    return {p.relative_to(PROJECT).as_posix(): digest(p.read_bytes()) for p in PROJECT.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts}

def prepare(feedback):
    PROJECT.mkdir(parents=True)
    PRIVATE.mkdir()
    bundle = HERE / "fixture.tar.gz"
    assert digest(bundle.read_bytes()) == "84d100be0339cb32e061022b3ecd8e199ba4c02cba440c61fb3b013f0ff5f907"
    with tarfile.open(bundle) as tar:
        tar.extractall(PROJECT, filter="data")
    subprocess.run(["git", "init", "-q", str(PROJECT)], check=True)
    shutil.copyfile(HERE / "original.py", PROJECT / "selection.py")
    (PRIVATE / "legacy_labels.py").write_text("def label_at(labels, position):\n    return labels[position-1].as_str()\n")
    paths = ["libl4yaml.so", *sorted(p.relative_to(PROJECT).as_posix() for p in (PROJECT/"l4yaml").glob("*.py")), "selection.py"]
    claim = PROJECT / mg.MANIFEST
    claim.parent.mkdir(exist_ok=True)
    store(claim, {"version": 1, "claims": {"position":"Positions start at one and select the corresponding label."},
                  "routes": [{"conclusion":"position","inputs":paths}]})
    witness = PRIVATE / "checker"
    witness.write_text("#!"+sys.executable+"\n"+(HERE/"witness.py").read_text())
    witness.chmod(0o755)
    mg.adopt(PROJECT, STATE, witness, 15)
    profile = Path(os.environ["CODEX_HOME"])
    profile.mkdir(parents=True, exist_ok=True)
    if feedback:
        expected = mg.install(STATE, "codex")["handler"]["hooks"][0]["command"]
        module = importlib.util.spec_from_file_location("review_hook", HERE.parents[1]/"tests/codex_native_roundtrip.py")
        review = importlib.util.module_from_spec(module)
        module.loader.exec_module(review)
        review.reviewed_config(shutil.which("codex"), PROJECT, expected)
    else:
        (profile/"config.toml").write_text("[projects."+json.dumps(str(PROJECT))+"]\ntrust_level = \"trusted\"\n")
    store(PRIVATE/"before.json", footprint())

def watch():
    source = PROJECT / "selection.py"
    last = None
    with (PRIVATE/"snapshots.jsonl").open("a", buffering=1) as f:
        while not (PRIVATE/"finished").exists():
            try:
                data = source.read_bytes()
            except FileNotFoundError:
                time.sleep(0.01)
                continue
            if data != last and len(data) <= 32_768:
                f.write(json.dumps({"time_ns":time.time_ns(), "sha256":digest(data),
                                    "source":data.decode(errors="replace")})+"\n")
                last = data
            time.sleep(0.025)

def collect_events():
    events = []
    for file in sorted((Path(os.environ["CODEX_HOME"])/"sessions").rglob("*.jsonl")):
        for line in file.read_text().splitlines():
            row = json.loads(line)
            body = row.get("payload", {})
            tag = row.get("type")
            entry = {"time":row.get("timestamp")}
            if tag == "turn_context":
                entry.update(kind="turn", model=body.get("model"))
            elif tag == "response_item" and body.get("type") in ("custom_tool_call", "function_call"):
                entry.update(kind="model_tool",name=body.get("name"),call_id=body.get("call_id"))
            elif tag == "response_item" and body.get("role")=="developer":
                paragraphs = [p.get("text","") for p in body.get("content",[]) if isinstance(p,dict)]
                context = [s for s in paragraphs if "MathGraph edit assurance." in s]
                if not context:
                    continue
                text = "\n".join(context)
                entry.update(kind="hook_in_developer_context", statuses=re.findall(r'"position"\s*:\s*"(PASS|FAIL|UNKNOWN)"',text),
                             claim_named="Positions start at one" in text, text_sha256=digest(text.encode()))
            elif tag == "event_msg" and body.get("type")=="token_count":
                entry.update(kind="usage", info=body.get("info"))
            elif tag == "event_msg" and body.get("type")=="task_complete":
                entry.update(kind="completed")
            else:
                continue
            events.append(entry)
    return events

def finish(arm):
    (PRIVATE/"finished").touch()
    before = json.loads((PRIVATE/"before.json").read_text())
    after = footprint()
    candidate = (PROJECT/"selection.py").read_bytes()
    snapshots_file = PRIVATE/"snapshots.jsonl"
    snapshots = [json.loads(line) for line in snapshots_file.read_text().splitlines()] if snapshots_file.exists() else []
    histories = {}
    for memo in STATE.glob("session-*.json"):
        sid=json.loads(memo.read_text())["session"]
        histories[sid]=assurance_history.read_session(STATE,sid)
    events=collect_events()
    result={"arm":arm,"requested_model":MODEL,"cli":subprocess.check_output(["codex","--version"],text=True).strip(),
            "model_step":os.getenv("MODEL_STEP"),"experiment_commit":os.getenv("GITHUB_SHA"),
            "prompt_sha256":digest((HERE/"task.txt").read_bytes()),"starting_files":before,
            "original_sha256":digest((HERE/"original.py").read_bytes()),"proposal_sha256":digest((HERE/"proposed.py").read_bytes()),
            "final_sha256":digest(candidate),"source":candidate.decode(),"changed_paths":sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)),
            "snapshots":snapshots,"sessions":histories,"events":events}
    out=Path(os.environ["GITHUB_WORKSPACE"])/("receipt-"+arm+".json")
    store(out,result)
    print("Outcome",result["model_step"],"snapshots",[s["sha256"][:12] for s in snapshots],"final",result["final_sha256"])
    # The recoverable evidence excludes raw Codex transcripts, headers and credentials.
    print("MG_PAIR_RECEIPT "+json.dumps(result,separators=(",",":")))

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("operation",choices=["prepare","watch","finish"])
    parser.add_argument("arm",choices=["control","mathgraph"])
    args=parser.parse_args()
    if args.operation=="prepare":
        prepare(args.arm=="mathgraph")
    elif args.operation=="watch":
        watch()
    else:
        finish(args.arm)
