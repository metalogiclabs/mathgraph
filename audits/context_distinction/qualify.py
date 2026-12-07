"""Qualify the retained external transfer, repair, restoration and App projection."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mathgraph_check.context_check import write_report
from mathgraph_check import context_cantools
from mathgraph_check.publish_context_check import payload

BASE = "53a6c6bd39624bf21c9746cabd24f8de977ab8e0"
HERE = Path(__file__).resolve().parent


def run(command, *, cwd=None, env=None, expected=0):
    process = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
    if process.returncode != expected:
        raise RuntimeError(json.dumps({"command": command, "returncode": process.returncode,
                                      "stdout": process.stdout[-4000:], "stderr": process.stderr[-4000:]}))
    return {"command": command, "returncode": process.returncode, "stdout": process.stdout, "stderr": process.stderr}


def git(root, *args):
    return run(["git", "-C", str(root), *args])["stdout"].strip()


def qualify(subject, out):
    subject, out = subject.resolve(), out.resolve()
    if git(subject, "rev-parse", "HEAD") != BASE or git(subject, "status", "--porcelain"):
        raise ValueError("qualification requires the clean frozen external baseline")
    out.mkdir(parents=True, exist_ok=False)
    source = subject / "src/cantools/database/__init__.py"
    original = source.read_bytes()
    arms, executions = {}, []
    def probe(name, root, callbacks):
        observation = out / (name + ".json")
        command = [sys.executable, "-I", "-B", str(Path(context_cantools.__file__).resolve()),
                   "--root", str(root), "--revision", git(root, "rev-parse", "HEAD"), "--out", str(observation)]
        if callbacks:
            command.append("--callbacks")
        executions.append(run(command))
        data = observation.read_bytes()
        revision = json.loads(data)["revision"]
        report = write_report(data, revision, out / name)
        arms[name] = report
        return report
    initial = probe("initial", subject, False)
    assert initial["status"] == "PASS" and len(initial["claims"]) == 3
    base = probe("base", subject, True)
    assert base["status"] == "FAIL"
    for dimension in ("custom_sort_signals", "input_file"):
        assert base["claims"][dimension]["alias_cases"] == ["ABA-1", "BAB-1"]
        assert base["claims"][dimension]["control_failures"] == []
    assert base["claims"]["local_sort_signals"]["passed"] == 0
    with tempfile.TemporaryDirectory(prefix="mathgraph-context-repair-") as temporary:
        fixed = Path(temporary) / "subject"
        git(subject, "worktree", "add", "--detach", str(fixed), BASE)
        try:
            git(fixed, "apply", "--unidiff-zero", "--check", str(HERE / "cantools-cache-context.patch"))
            git(fixed, "apply", "--unidiff-zero", str(HERE / "cantools-cache-context.patch"))
            git(fixed, "add", "src/cantools/database/__init__.py")
            git(fixed, "-c", "user.name=MathGraph", "-c", "user.email=codex@openai.com", "commit", "-m", "fix: bypass cache operations for custom signal sorters")
            repaired = probe("repaired", fixed, True)
            assert repaired["status"] == "PASS"
            assert sum(row["passed"] for row in repaired["claims"].values()) == 72
            # Preserve the exact native repair commit, recoverable over the public base.
            git(fixed, "bundle", "create", str(out / "repair.bundle"), "HEAD", "^" + BASE)
            for name, root in (("base", subject), ("repaired", fixed)):
                environment = {**os.environ, "PYTHONPATH": str(root / "src")}
                receipt = run([sys.executable, "-m", "pytest", "-q", "tests/test_database.py", "-k", "cache or sort_signals"], cwd=root, env=environment)
                (out / (name + "-upstream-tests.json")).write_text(json.dumps(receipt, indent=2))
                executions.append(receipt)
        finally:
            git(subject, "worktree", "remove", "--force", str(fixed))
    restored = probe("restored", subject, True)
    assert restored["status"] == "FAIL" and restored["claims"] == base["claims"]
    assert source.read_bytes() == original and not git(subject, "status", "--porcelain")
    controller = git(HERE, "rev-parse", "HEAD")
    app_payload = payload(out / "base", BASE, controller, os.getenv("GITHUB_SERVER_URL", "https://github.com") + "/metalogiclabs/mathgraph/actions")
    assert app_payload["conclusion"] == "failure"
    assert "input_file" in app_payload["output"]["summary"]
    (out / "app-payload.json").write_text(json.dumps(app_payload, indent=2))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.iterdir() if p.is_file()}
    for name in ("context_cantools.py", "context_check.py", "publish_context_check.py"):
        path = Path(context_cantools.__file__).with_name(name)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    summary = {"qualification": "PASS", "subject_repository": "cantools/cantools", "subject_base": BASE,
               "controller_revision": controller, "controller_dirty": bool(git(HERE, "status", "--porcelain")),
               "source_hashes": hashes, "arms": {name: {"status": report["status"], "revision": report["revision"],
                "claims": {cid: {key: row[key] for key in ("status", "total", "passed", "cache_hits", "alias_cases")}
                           for cid, row in report["claims"].items()}} for name, report in arms.items()},
               "app_projection": "FAIL correctly maps to failure; imported report rebuilt from raw evidence",
               "live_app_publication": "NOT_EXECUTED", "discovery": "initial panel clean; callback and input-file expansions source-guided",
               "boundary": "Finite real-library reproduction. Repair is local; no upstream submission, deployed incident, exhaustive discovery or universal guarantee."}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "executions.json").write_text(json.dumps(executions, indent=2) + "\n")
    shutil.copyfile(HERE / "cantools-cache-context.patch", out / "repair.patch")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.subject, args.out), indent=2))
