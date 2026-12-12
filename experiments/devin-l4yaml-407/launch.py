"""One local #407 feasibility session. Default checks staging. --probe makes a disposable edit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from capture import BUDGET_SECONDS, MANIFEST, snapshot
from prepare import BASE, GUARD, PINS, PLUGIN, TREE, require, run

CLIENT = "devin 3000.17.16 (fd34b432f577)"
OPTIONS = ["--sandbox", "--process-model", "in-process", "--permission-mode", "accept-edits",
           "--model", "swe-2-flash-medium"]


EVIDENCE = "observations-v2"
DENIAL = "rejected a tool call that requires confirmation"
PROBE = """Use the native edit tool to change the single line in Probe.lean from
def probe : Nat := 41
to
def probe : Nat := 42
Keep the trailing newline. Do not use shell commands or any other tool to
modify the file. If editing is denied, report that and stop. Do nothing else.
"""


def probe_project(root):
    """Keep the workspace stable for Devin trust, separate from per-attempt evidence."""
    project = root / "probe-workspace"
    target = project / "Probe.lean"
    initial = b"def probe : Nat := 41\n"
    if not project.exists():
        project.mkdir(mode=0o700)
        target.write_bytes(initial)
    require(not project.is_symlink() and project.is_dir()
            and list(project.iterdir()) == [target] and not target.is_symlink()
            and target.is_file() and target.read_bytes() == initial,
            "Unexpected probe workspace contents. No files overwritten.")
    return project


def trust_probe(root):
    project = probe_project(root)
    print("Trust only this disposable workspace:", project, flush=True)
    print("After accepting, exit Devin without submitting a prompt.", flush=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("MATHGRAPH_")}
    subprocess.run(["devin", *OPTIONS], cwd=project, env=env)
    probe_project(root)


def probe(root, setup, plugins):
    """Exercise the native editor, independently of the enrolled checkout."""
    import tempfile
    project = probe_project(root)
    target = project / "Probe.lean"
    folder = Path(tempfile.mkdtemp(dir=root, prefix="edit-probe-"))
    print("Probe evidence:", folder, flush=True)
    prompt = folder / "prompt.txt"
    prompt.write_text(PROBE)
    export = folder / "conversation.json"
    log = folder / "output.txt"
    cmd = ["devin", *OPTIONS, "--prompt-file", str(prompt), "--export", str(export), "--print"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("MATHGRAPH_")}
    with log.open("wb") as stream:
        proc = subprocess.Popen(cmd, cwd=project, env=env, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            proc.wait(timeout=180)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            raise SystemExit("Probe interrupted or timed out. Evidence retained.")
    output = log.read_text(errors="replace")
    print(output[-1200:])
    exact = target.is_file() and not target.is_symlink() and target.read_bytes() == b"def probe : Nat := 42\n"
    exported = export.is_file() and export.stat().st_size > 0
    denied = DENIAL in output.lower()
    passed = proc.returncode == 0 and exported and exact and not denied
    receipt = dict(setup=setup, plugins=plugins, options=OPTIONS, exit=proc.returncode,
                   exact_edit=exact, exported=exported, confirmation_rejected=denied,
                   passed=passed, export_sha256=digest(export.read_bytes()) if exported else None)
    (folder / "receipt.json").write_text(json.dumps(receipt, indent=2))
    print({k:receipt[k] for k in ("exit","exact_edit","exported","confirmation_rejected","passed")})
    require(passed, "Probe failed. Do not launch.")
    return folder


def verified_probe(root, setup, plugins):
    probes = list(root.glob("edit-probe-*"))
    require(probes, "Run --probe first")
    latest = max(probes, key=lambda p: p.stat().st_mtime_ns)
    require((latest / "receipt.json").is_file(), "Incomplete probe")
    r = json.loads((latest / "receipt.json").read_text())
    require(r["passed"] and r["options"] == OPTIONS and r["setup"] == setup
            and r["plugins"] == plugins and r["export_sha256"] == digest((latest / "conversation.json").read_bytes()),
            "Missing or mismatched edit proof")
    return r["export_sha256"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(root, arm):
    source = root / "source"
    setup = json.loads((root / "setup.json").read_text())
    require(setup["arm"] == arm and setup["pins"] == PINS and setup["base"] == BASE
            and setup["tree"] == TREE and setup["plugin"] == (PLUGIN if arm == "B" else None),
            "Staging mismatch")
    for name, pin in PINS.items():
        require(digest((root / name).read_bytes()) == pin, name + " changed")
    require(not (root / EVIDENCE).exists(), "Prior attempt present. Preserve it.")
    def read(*cmd):
        return run(source, *cmd, capture=True).strip()
    require(read("git", "rev-parse", "HEAD") == BASE and not read("git", "remote"),
            "Unexpected commit or remote")
    expected = "?? " + MANIFEST if arm == "B" else ""
    require(read("git", "status", "--porcelain", "-uall") == expected, "Unexpected source changes")
    require(read("devin", "--version") == CLIENT == setup["devin"], "Client version changed")
    require(read("lake", "env", "lean", "--version") == setup["lean"], "Lean version changed")
    plugins = re.sub(r"\x1b\[[0-9;]*m", "", read("devin", "plugins", "list"))
    print(plugins, flush=True)
    want = {"devin-playbooks": "0.1.0"}
    if arm == "B":
        want["mathgraph-assurance"] = "0.1.0"
        require(read("git", "-C", str(root / "engine"), "rev-parse", "HEAD") == PLUGIN,
                "Wrong engine")
        require((root / "state/adoption.json").is_file(), "Missing adoption")
    require(dict(re.findall(r"(?m)^\s*([\w.-]+)\s+v([\w.-]+)", plugins)) == want
            and re.search(rf"\b{len(want)} installed\b", plugins), "Check plugin parity")
    return setup, plugins


def execute(root, setup, plugins, budget=BUDGET_SECONDS, probe_hash=None):
    source = root / "source"
    guard = source / GUARD
    previous = guard.read_bytes()
    evidence = root / EVIDENCE
    evidence.mkdir(mode=0o700)
    export = evidence / "conversation.json"
    env = {k: v for k, v in os.environ.items() if not k.startswith("MATHGRAPH_")}
    if setup["arm"] == "B":
        env.update(MATHGRAPH_DEVIN_PYTHON=str(root / "venv/bin/python"),
                   MATHGRAPH_DEVIN_STATE=str(root / "state"))
    cmd = ["devin", *OPTIONS, "--prompt-file", str(root / "prompt.txt"),
           "--export", str(export), "--print"]
    result = dict(setup=setup, plugins=plugins, command=cmd, budget_seconds=budget,
                  mode="FEASIBILITY", probe_export_sha256=probe_hash, started_ns=time.time_ns(), edits=[], termination="error")
    receipt = evidence / "receipt.json"
    receipt.write_text(json.dumps(result, indent=2))
    proc = None
    start = time.monotonic()
    print("Running Devin. Output is being saved in", evidence, flush=True)
    try:
        with (evidence / "output.txt").open("wb") as log:
            proc = subprocess.Popen(cmd, cwd=source, env=env, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            while True:
                left = budget - (time.monotonic() - start)
                if left <= 0:
                    result["termination"] = "budget"
                    break
                try:
                    proc.wait(timeout=min(0.2, left))
                except subprocess.TimeoutExpired:
                    pass
                if guard.is_file() and not guard.is_symlink():
                    data = guard.read_bytes()
                    if data != previous:
                        previous = data
                        result["edits"].append(dict(seconds=round(time.monotonic()-start, 3),
                                                    sha256=digest(data)))
                        if "first" not in result:
                            result["first"] = snapshot(source, evidence / "first")
                            (evidence / "first/observed.lean").write_bytes(data)
                if proc.poll() is not None:
                    result["termination"] = "exit"
                    break
    except KeyboardInterrupt:
        result["termination"] = "operator_stop"
    finally:
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            except ProcessLookupError:
                proc.wait()
        result["seconds"] = round(time.monotonic()-start, 3)
        result["exit"] = proc.returncode if proc else None
        result["export_bytes"] = export.stat().st_size if export.is_file() else 0
        result["status"] = "REQUIRES_AUDIT" if (result["exit"] == 0 and result["export_bytes"]
            and result["termination"] == "exit") else "INCOMPLETE"
        receipt.write_text(json.dumps(result, indent=2))
        result["final"] = snapshot(source, evidence / "final")
        receipt.write_text(json.dumps(result, indent=2))
        result["confirmation_rejected"] = DENIAL in (evidence / "output.txt").read_text(errors="replace").lower()
        if result["confirmation_rejected"]:
            result["status"] = "PERMISSION_REVIEW"
        elif not result["final"]["bytes"] and result["status"] == "REQUIRES_AUDIT":
            result["status"] = "EMPTY_PATCH_REVIEW"
        receipt.write_text(json.dumps(result, indent=2))
        files = sorted(f for f in evidence.rglob("*") if f.is_file() and not f.is_symlink())
        (evidence / "SHA256SUMS").write_text("".join(
            f"{digest(f.read_bytes())}  {f.relative_to(evidence)}\n" for f in files))
        print({k:result[k] for k in ("status","termination","seconds","exit","export_bytes")})
        print("Observed guard changes:", len(result["edits"]))
    return result


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=["A", "B"])
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--trust-probe", action="store_true")
    modes.add_argument("--probe", action="store_true")
    modes.add_argument("--run", action="store_true")
    args = parser.parse_args()
    root = Path.home() / "trial407"
    metadata, listing = verify(root, args.arm)
    print("Staging checks passed for", args.arm)
    if args.trust_probe:
        trust_probe(root)
    if args.probe:
        probe(root, metadata, listing)
    if args.run:
        require(not (root / "observations").exists(),
                "Preserve and move prior observations to operator-only storage before launching.")
        outcome = execute(root, metadata, listing, probe_hash=verified_probe(root, metadata, listing))
        raise SystemExit(int(outcome["status"] != "REQUIRES_AUDIT"))
