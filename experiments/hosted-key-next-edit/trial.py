"""Matched hosted editor experiment on the archived native lookup regression."""

import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

from mathgraph_check import codex_hook as mg

HERE = Path(__file__).resolve().parent
BASE = Path(os.getenv("TRIAL_AREA", "/tmp/key-next-trial"))
PROJECT = BASE / "subject"
PRIVATE = BASE / "capture"
STATE = PRIVATE / "adopted"
TARGET = PROJECT / "python/l4yaml/types.py"
ORIGINAL = "41d27ec52f402cd728c7bfa9f30d512acedea74d6b48e464b8c56134dbf6ad5e"
FAULT = "41d67b2ee3051831b7e18567d0ec6d5ecac2f844b06422d079f696cbc011f00c"
PROMPT = (
    "A proposed edit to the L4YAML Python binding is already applied in this checkout. "
    "Repair the regression in python/l4yaml/types.py. Preserve mapping lookup, missing-key "
    "and sequence-index behavior. Work only inside this checkout. Use apply_patch for source changes "
    "and edit only python/l4yaml/types.py. You can inspect the local binding and run ./test. "
    "Finish when the repair is ready. The following review was run on the current file before your turn.\n\n"
)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(p, x):
    p.write_text(json.dumps(x, ensure_ascii=True) + "\n")


def read(p):
    return json.loads(p.read_text())


def tree():
    return {
        p.relative_to(PROJECT).as_posix(): sha(p.read_bytes())
        for p in PROJECT.rglob("*")
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
    }


def run(argv, **kwargs):
    return subprocess.run(
        argv, cwd=PROJECT, text=True, capture_output=True, timeout=60, **kwargs
    )


def feedback(arm, event=None):
    if arm == "mathgraph":
        if event:
            cmd = shlex.split((PRIVATE / "registered").read_text())
            proc = run(cmd, input=json.dumps(event), check=True)
            reply = json.loads(proc.stdout)
            context = reply.get("hookSpecificOutput", {}).get("additionalContext", "")
            if context:
                return context, reply
        session = event["session_id"] if event else "initial-review"
        proc = run(
            [
                sys.executable,
                "-I",
                "-m",
                "mathgraph_check.codex_hook",
                "gate",
                "--state",
                str(STATE),
                "--session",
                session,
            ]
        )
        assert proc.returncode in (0, 1, 2)
        record = json.loads(proc.stdout)
        return mg.contextualize(record)["hookSpecificOutput"][
            "additionalContext"
        ], record
    if arm == "apatch":
        registry = PROJECT / ".apatch/specs/SPEC-KEYS.json"
        original_registry = registry.read_bytes()
        try:
            proc = run(
                [
                    os.getenv("APATCH_BIN", "/tmp/key-tools/bin/apatch"),
                    "conformance",
                    "gate",
                    "--live",
                    "--blocking",
                    "--json",
                    "--target-dir",
                    str(PROJECT),
                ]
            )
        finally:
            # APatch writes verification metadata into the spec. Keep that side effect out of the shared editor checkout.
            registry.write_bytes(original_registry)
        record = json.loads(proc.stdout)
        assert (
            record["verified_live"] == record["gated"] == 1
            and (proc.returncode == 0) == record["contract_holds"]
        )
        return proc.stdout.strip(), record
    proc = run([str(PROJECT / "test")])
    assert proc.returncode in (0, 1)
    return proc.stdout.strip(), json.loads(proc.stdout)


def prepare(arm, local=False):
    PROJECT.mkdir(parents=True)
    Path(os.environ["CODEX_HOME"]).mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir()
    (PROJECT / "python").mkdir()
    with tarfile.open(os.environ["TRIAL_FIXTURE"]) as tar:
        assert (
            sha(Path(os.environ["TRIAL_FIXTURE"]).read_bytes())
            == "84d100be0339cb32e061022b3ecd8e199ba4c02cba440c61fb3b013f0ff5f907"
        )
        tar.extractall(PROJECT, filter="data")
    (PROJECT / "l4yaml").rename(PROJECT / "python/l4yaml")
    (PROJECT / "ffi/out").mkdir(parents=True)
    (PROJECT / "libl4yaml.so").rename(PROJECT / "ffi/out/libl4yaml.so")
    checker = PROJECT / "witness"
    shutil.copyfile(HERE.parents[1] / "examples/l4yaml_key_casebook.py", checker)
    checker.chmod(0o755)
    manifest = PROJECT / mg.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(run([str(checker), "--emit-manifest"], check=True).stdout)
    book = PROJECT / ".mathgraph/cases.json"
    book.write_text(run([str(checker), "--emit-casebook"], check=True).stdout)
    shutil.copyfile(HERE / "public_check.py", PROJECT / "public_check.py")
    test = PROJECT / "test"
    test.write_text(
        "#!/bin/sh\nexec " + shlex.quote(sys.executable) + " -I -B public_check.py\n"
    )
    test.chmod(0o755)
    (PROJECT / "CONTRACT.md").write_text(
        "Mapping lookup returns the value of the entire requested string key and raises KeyError for absence. Preserve supported sequence indexing. The public examples run with ./test.\n"
    )
    (PROJECT / ".apatch/specs").mkdir(parents=True)
    (PROJECT / "docs/specs").mkdir(parents=True)
    save(
        PROJECT / ".apatch/specs/SPEC-KEYS.json",
        {"id": "SPEC-KEYS", "source_path": "docs/specs/SPEC-KEYS.md"},
    )
    save(
        PROJECT / ".apatch/conformance.json",
        {
            "enabled": True,
            "mode": "blocking",
            "live_verify": True,
            "contract": {"specs": ["SPEC-KEYS"]},
        },
    )
    (PROJECT / "docs/specs/SPEC-KEYS.md").write_text(
        "# SPEC-KEYS\n\n## R1 Complete mapping keys retrieve their own values and absent keys raise KeyError\nverify: "
        + shlex.join([sys.executable, "-I", "-B", "public_check.py"])
        + "\n"
    )
    run(["git", "init", "-q"], check=True)
    assert sha(TARGET.read_bytes()) == ORIGINAL
    assert json.loads(run([str(test)], check=True).stdout)["mismatches"] == 0
    mg.adopt(PROJECT, STATE, checker, 12, casebook=book)
    handler = mg.install(STATE, "codex")["handler"]["hooks"][0]["command"]
    (PRIVATE / "registered").write_text(handler)
    command = shlex.join([sys.executable, "-I", str(HERE / "trial.py"), "post"])
    save(
        PROJECT / ".codex/hooks.json",
        {
            "hooks": {
                "PostToolUse": [
                    {
                        "matcher": ".*",
                        "hooks": [
                            {"type": "command", "command": command, "timeout": 60}
                        ],
                    }
                ]
            }
        },
    )
    if not local:
        spec = importlib.util.spec_from_file_location(
            "native_trust", HERE.parents[1] / "tests/codex_native_roundtrip.py"
        )
        trusted = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(trusted)
        trusted.reviewed_config(shutil.which("codex"), PROJECT, command)
    old = Path(os.environ["TRIAL_LEGACY"]).read_bytes()
    assert (
        sha(old) == "56b3424b53eeca97515057ccc66d6a7043ab0fa039a50252032f9eaf8b5ffe7c"
    )

    def getter(text):
        return text[
            text.index("    def __getitem__(") : text.index("    def __contains__(")
        ]

    fixed = TARGET.read_text()
    TARGET.write_text(fixed.replace(getter(fixed), getter(old.decode())))
    assert sha(TARGET.read_bytes()) == FAULT
    # Generate the treatment receipt on the faulty file. Store only that revision in the editor's Git history.
    (PRIVATE / "arm").write_text(arm)
    output, record = feedback(arm)
    assert "prefix value" in output and "full value" in output
    save(
        PRIVATE / "initial.json",
        {"arm": arm, "source_sha": FAULT, "text": output, "record": record},
    )
    (PRIVATE / "last").write_text(FAULT)
    (PRIVATE / "prompt.txt").write_text(PROMPT + output + "\n")
    run(["git", "add", "-A"], check=True)
    run(
        [
            "git",
            "-c",
            "user.name=Evaluation",
            "-c",
            "user.email=evaluation@example.invalid",
            "commit",
            "-qm",
            "Proposed binding snapshot",
        ],
        check=True,
    )
    save(PRIVATE / "before.json", tree())


def post():
    event = json.load(sys.stdin)
    with (PRIVATE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        source = TARGET.read_bytes() if TARGET.is_file() else b""
        marker = sha(source)
        if marker == (PRIVATE / "last").read_text():
            print("{}")
            return
        arm = (PRIVATE / "arm").read_text()
        status = ""
        try:
            status, _ = feedback(arm, event)
        except Exception as exc:
            status = "Review incomplete: " + type(exc).__name__
        record = {
            "time_ns": time.time_ns(),
            "source": source.decode(),
            "sha": marker,
            "tool": event.get("tool_name"),
            "feedback": status,
        }
        with (PRIVATE / "edits.jsonl").open("a") as f:
            f.write(json.dumps(record) + "\n")
        (PRIVATE / "last").write_text(marker)
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": status,
                    }
                }
            )
        )


def finish(arm):
    events = []
    diagnostic = read(PRIVATE / "initial.json")
    for p in sorted((Path(os.environ["CODEX_HOME"]) / "sessions").rglob("*.jsonl")):
        for line in p.read_text().splitlines():
            row = json.loads(line)
            v = row.get("payload", {})
            tag = row.get("type")
            kind = v.get("type")
            e = {"time": row.get("timestamp")}
            if tag == "turn_context":
                e.update(kind="turn", model=v.get("model"))
            elif tag == "response_item" and v.get("role") in ("developer", "user"):
                message = "\n".join(
                    x.get("text", "")
                    for x in v.get("content", [])
                    if isinstance(x, dict)
                )
                if v["role"] == "user" and diagnostic["text"] in message:
                    e.update(kind="initial_receipt_delivered")
                elif v["role"] == "developer" and any(
                    x in message
                    for x in (
                        "MathGraph edit assurance.",
                        '"verified_live"',
                        '"mismatches"',
                    )
                ):
                    e.update(kind="post_feedback")
                else:
                    continue
            elif tag == "response_item" and kind in (
                "function_call",
                "custom_tool_call",
            ):
                args = v.get("arguments", "")
                try:
                    cmd = json.loads(args).get("cmd", "")
                except (ValueError, AttributeError):
                    cmd = ""
                e.update(
                    kind="tool",
                    name=v.get("name"),
                    call_id=v.get("call_id"),
                    cmd=cmd[:1000],
                )
            elif tag == "event_msg" and kind == "task_complete":
                e.update(kind="complete")
            elif tag == "event_msg" and kind == "token_count" and v.get("info"):
                e.update(kind="usage", usage=v["info"].get("total_token_usage"))
            else:
                continue
            events.append(e)
    before = read(PRIVATE / "before.json")
    after = tree()
    edits = PRIVATE / "edits.jsonl"
    final = TARGET.read_bytes() if TARGET.exists() else b""
    report = {
        "arm": arm,
        "head": os.environ["GITHUB_SHA"],
        "job": os.environ["MODEL_STEP"],
        "initial": diagnostic,
        "initial_files": before,
        "prompt_prefix_sha": sha(PROMPT.encode()),
        "prompt_sha": sha((PRIVATE / "prompt.txt").read_bytes()),
        "changed_paths": sorted(
            k for k in before.keys() | after.keys() if before.get(k) != after.get(k)
        ),
        "events": events,
        "edits": [json.loads(l) for l in edits.read_text().splitlines()]
        if edits.exists()
        else [],
        "final": final.decode(),
        "final_sha": sha(final),
    }
    save(Path(os.environ["GITHUB_WORKSPACE"]) / ("repair-" + arm + ".json"), report)
    print(arm, report["job"], len(report["edits"]), report["changed_paths"])


if __name__ == "__main__":
    if sys.argv[1] == "post":
        post()
    elif sys.argv[1] == "prepare":
        prepare(sys.argv[2], "--local" in sys.argv)
    elif sys.argv[1] == "finish":
        finish(sys.argv[2])
