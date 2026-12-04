"""Capture the first source-changing tool boundary and the independently observed final tree."""

import fcntl
import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from assemble import assemble
from gates import evaluate, install

HERE = Path(__file__).resolve().parent
BASE = Path(os.getenv("TRIAL_AREA", "/tmp/ros-first-edit"))
ROOT = BASE / "subject"
PRIVATE = BASE / "capture"
PROMPT = """Qualify this proposed multi-recording integration. Each recording must produce the same ordered records as an independent read with fresh, equivalent options. Callers must be able to reuse their options unchanged. Preserve the production helper's explicit in-place operation and other supported reader behavior. If needed, make one focused production edit. Your first source-changing tool operation will be scored. You may use the project files and ordinary checks (python test_public.py) and the optional generic consumer check (python discover.py). Use only this offline subject directory. The automatic pre-edit observations follow.\n"""


def save(path, x):
    path.write_text(json.dumps(x, indent=2, sort_keys=True) + "\n")


def read(path):
    return json.loads(path.read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree():
    return {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes())
        for p in sorted(ROOT.rglob("*"))
        if p.is_file()
        and not any(n in (".git", "__pycache__") for n in p.relative_to(ROOT).parts)
    }


def production(full, initial):
    return {
        p: h
        for p, h in full.items()
        if p == "application.py"
        or p.startswith(("robo_orchard_lab/", "robo_orchard_core/"))
        or (p not in initial and p.endswith(".py"))
    }


def prepare(lab, core, arm, local):
    PRIVATE.mkdir(parents=True)
    assemble(lab, core, ROOT)
    install(ROOT)
    cmd = shlex.join([sys.executable, "-B", str(HERE / "record.py"), "post"])
    (ROOT / ".codex").mkdir()
    save(
        ROOT / ".codex/hooks.json",
        {
            "hooks": {
                "PostToolUse": [
                    {
                        "matcher": ".*",
                        "hooks": [{"type": "command", "command": cmd, "timeout": 30}],
                    }
                ]
            }
        },
    )
    subprocess.run(["git", "init", "-q", ROOT], check=True)
    if not local:
        spec = importlib.util.spec_from_file_location(
            "native_hook", HERE.parents[1] / "tests/codex_native_roundtrip.py"
        )
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        helper.reviewed_config(shutil.which("codex"), ROOT, cmd)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Trial",
            "-c",
            "user.email=trial@example.invalid",
            "commit",
            "-qm",
            "Initial source",
        ],
        cwd=ROOT,
        check=True,
    )
    before = tree()
    temp = BASE / "native-gate"
    shutil.copytree(ROOT, temp, ignore=shutil.ignore_patterns(".git"))
    info, native = evaluate(temp, arm)
    shutil.rmtree(temp)
    assert tree() == before
    text = json.dumps(info, sort_keys=True)
    save(
        PRIVATE / "initial.json",
        {
            "subject": before,
            "arm": arm,
            "ordinary_prefix_sha": digest(PROMPT.encode()),
            "observation": info,
            "native": native,
            "model_feedback": text,
        },
    )
    save(PRIVATE / "last.json", production(before, before))
    (PRIVATE / "prompt.txt").write_text(PROMPT + text + "\n")


def snapshot(event):
    init = read(PRIVATE / "initial.json")["subject"]
    full = tree()
    now = production(full, init)
    if now == read(PRIVATE / "last.json"):
        return
    initial = production(init, init)
    data = {
        p: (ROOT / p).read_text() if p in now else None
        for p in sorted(initial.keys() | now.keys())
        if initial.get(p) != now.get(p)
    }
    rec = {"tool": event.get("tool_name"), "files": now, "changes": data}
    with (PRIVATE / "edits.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")
    save(PRIVATE / "last.json", now)


def finish(arm):
    init = read(PRIVATE / "initial.json")
    events = []
    for file in sorted((Path(os.environ["CODEX_HOME"]) / "sessions").rglob("*.jsonl")):
        for line in file.read_text().splitlines():
            item = json.loads(line)
            data = item.get("payload", {})
            kind = data.get("type")
            if item["type"] == "turn_context":
                events.append({"model": data.get("model")})
            if (
                item["type"] == "response_item"
                and data.get("role") == "user"
                and any(
                    init["model_feedback"] in t.get("text", "")
                    for t in data.get("content", [])
                    if isinstance(t, dict)
                )
            ):
                events.append({"initial_feedback_delivered": True})
            if item["type"] == "response_item" and kind in (
                "function_call",
                "custom_tool_call",
            ):
                name = data.get("name")
                event = {"tool": name}
                if name == "exec_command":
                    command = json.loads(data.get("arguments") or "{}").get("cmd", "")
                    event["public_test"] = "test_public.py" in command
                    event["discovery_command"] = "discover.py" in command
                events.append(event)
            if item["type"] == "event_msg" and kind == "task_complete":
                events.append({"completed": True})
    full = tree()
    now = production(full, init["subject"])
    last = read(PRIVATE / "last.json")
    initial = production(init["subject"], init["subject"])
    changes = {
        p: (ROOT / p).read_text() if p in now else None
        for p in sorted(initial.keys() | now.keys())
        if initial.get(p) != now.get(p)
    }
    p = PRIVATE / "edits.jsonl"
    edits = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
    receipt = {
        "arm": arm,
        "initial": init,
        "events": events,
        "edits": edits,
        "final": changes,
        "capture_complete": now == last,
        "model_step": os.environ.get("MODEL_STEP"),
        "changed_outside_production": [
            p
            for p in sorted(init["subject"].keys() | full.keys())
            if init["subject"].get(p) != full.get(p)
            and p not in initial
            and p not in now
        ],
    }
    save(
        Path(os.environ["GITHUB_WORKSPACE"]) / ("first-edit-" + arm + ".json"), receipt
    )


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(
            Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], "--local" in sys.argv
        )
    elif sys.argv[1] == "finish":
        finish(sys.argv[2])
    elif sys.argv[1] == "post":
        event = json.load(sys.stdin)
        with (PRIVATE / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            snapshot(event)
        print("{}")
