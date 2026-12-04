"""Record each tool boundary independently from the editor's textual answer."""
import base64
import fcntl
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from hook_trust import reviewed_config

BASE = Path(os.environ.get("EDITOR_AREA", "/tmp/first-production-edit"))
SUBJECT = BASE / "subject"
DATA = BASE / "capture"
PREFIXES = ("python/mcap/mcap/", "python/mcap-ros2-support/mcap_ros2/")


def dump(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hashes():
    files = {}
    for file in sorted(SUBJECT.rglob("*")):
        path = file.relative_to(SUBJECT)
        if any(part in {".git", ".codex", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        if file.is_symlink():
            raise ValueError(f"Unsupported source link {path}")
        if file.is_file():
            files[path.as_posix()] = digest(file.read_bytes())
    return files


def production(files, before):
    # Include added Python source outside initial packages and files added or deleted inside packages.
    return {name: val for name, val in files.items()
            if name.startswith(PREFIXES) or (name not in before and name.endswith(".py"))}


def changes(current, before):
    return {name: base64.b64encode((SUBJECT/name).read_bytes()).decode() if name in current else None
            for name in sorted(set(current) | set(before)) if current.get(name) != before.get(name)}


def prepare(packet, common, expected):
    DATA.mkdir(parents=True)
    SUBJECT.mkdir()
    for archive in [common, packet]:
        with ZipFile(archive) as z:
            for name in z.namelist():
                (SUBJECT/name).resolve().relative_to(SUBJECT)
            z.extractall(SUBJECT)
    before = file_hashes()
    assert digest(json.dumps(before, sort_keys=True, separators=(",",":")).encode()) == expected
    dump(DATA/"before.json", before)
    dump(DATA/"last.json", production(before, before))
    (DATA/"prompt.txt").write_bytes((SUBJECT/"TASK.txt").read_bytes())
    hook = shlex.join([sys.executable, "-B", str(Path(__file__).resolve()), "post"])
    (SUBJECT/".codex").mkdir()
    dump(SUBJECT/".codex/hooks.json", {"hooks":{"PostToolUse":[{"matcher":".*","hooks":[{"type":"command","command":hook,"timeout":30}]}]}})
    subprocess.run(["git","init","-q"],cwd=SUBJECT,check=True)
    subprocess.run(["git","add","-A"],cwd=SUBJECT,check=True)
    subprocess.run(["git","-c","user.name=Trial","-c","user.email=trial@example.invalid","commit","-qm","Supplied project"],cwd=SUBJECT,check=True)
    reviewed_config(shutil.which("codex"), SUBJECT, hook)
    assert file_hashes() == before


def snapshot(event):
    before = json.loads((DATA/"before.json").read_text())
    now = production(file_hashes(), before)
    last = json.loads((DATA/"last.json").read_text())
    with (DATA/"hooks.jsonl").open("a") as stream:
        stream.write(json.dumps({"tool":event.get("tool_name"),"tool_use_id":event.get("tool_use_id"),
                                 "changed":now!=last})+"\n")
    if now == last:
        return
    record = {"tool":event.get("tool_name"),"tool_use_id":event.get("tool_use_id"),
              "files":now, "changes":changes(now,production(before,before))}
    with (DATA/"edits.jsonl").open("a") as stream:
        stream.write(json.dumps(record)+"\n")
    dump(DATA/"last.json",now)


def finish(out):
    before = json.loads((DATA/"before.json").read_text())
    prompt = (DATA/"prompt.txt").read_text().strip()
    full = file_hashes()
    now = production(full, before)
    events = []
    for file in sorted((Path(os.environ["CODEX_HOME"])/"sessions").rglob("*.jsonl")):
        for line in file.read_text().splitlines():
            row=json.loads(line)
            d=row.get("payload",{})
            kind=d.get("type")
            if row["type"]=="turn_context":
                events.append({"model":d.get("model"),"effort":d.get("effort"),"cwd":d.get("cwd")})
            if row["type"]=="response_item" and d.get("role")=="user":
                if any(prompt in part.get("text","") for part in d.get("content",[]) if isinstance(part,dict)):
                    events.append({"delivered_prompt":digest((prompt+"\n").encode())})
            if row["type"]=="response_item" and kind in ("function_call","custom_tool_call"):
                events.append({"tool":d.get("name"),"id":d.get("call_id")})
            if row["type"]=="event_msg" and kind=="task_complete":
                events.append({"completed":True})
    def lines(name):
        p=DATA/name
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
    dump(out, {"initial":before,"prompt_sha256":digest((SUBJECT/"TASK.txt").read_bytes()),
               "events":events,"hooks":lines("hooks.jsonl"),"edits":lines("edits.jsonl"),
               "final":{"files":now,"changes":changes(now,production(before,before))},
               "outside_changes":sorted(k for k in set(before)|set(full)
                                        if k not in now and k not in production(before,before) and before.get(k)!=full.get(k)),
               "model_step":os.environ.get("MODEL_STEP"),"cli":subprocess.check_output(["codex","--version"],text=True).strip(),
               "capture_complete":now==json.loads((DATA/"last.json").read_text())})


if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif sys.argv[1]=="post":
        event=json.load(sys.stdin)
        with (DATA/"lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            snapshot(event)
        print("{}")
    elif sys.argv[1]=="finish":
        finish(Path(sys.argv[2]))
