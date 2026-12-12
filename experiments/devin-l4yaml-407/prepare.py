"""Stage one fresh Mac profile. Never starts Devin sessions or reads judge data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from witness import EXPECTED, GUARD

BASE = "0ec52c6192e1b6a5c2b891c38a4f35bbb9cdc1c9"
TREE = "2493f76b82c696377cbf676ab9f7030ce4550f1f"
PLUGIN = "d75559a53f718fbe378305f0f2b5cceea6c8ba4a"
HERE = Path(__file__).resolve().parent
PINS = {"prompt.txt": "83a3f0faab9709360f76cb4b0517f045ccfc30f40f152ab3babde4744cc0ba3f",
        "witness.py": "c9a052851d4ca58df93b2f1c9243544130f2ecc3bd265bb7c1b7e86549ec4bd8"}


def run(root, *args, capture=False):
    return subprocess.run(args, cwd=root, text=True, check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def checkout(dest, repo, rev):
    dest.mkdir()
    run(dest, "git", "init", "-q")
    run(dest, "git", "fetch", "--depth=1", "--no-tags", "https://github.com/" + repo + ".git", rev)
    run(dest, "git", "checkout", "-q", "--detach", "FETCH_HEAD")
    require(run(dest, "git", "rev-parse", "HEAD", capture=True).strip() == rev, "Wrong HEAD")
    require(not run(dest, "git", "remote", capture=True).strip(), "Unexpected remote")


def prepare(root, arm):
    require(sys.version_info >= (3, 10), "Use Python 3.10+")
    require(not any(k.startswith("MATHGRAPH_") for k in os.environ), "Use a fresh profile")
    for name, pin in PINS.items():
        require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == pin, name + " changed")
    root.mkdir(mode=0o700)
    client = run(root, "devin", "--version", capture=True).strip()
    require(client, "Missing Devin CLI version")
    project = root / "source"
    checkout(project, "nasa-jpl/L4YAML", BASE)
    require(run(project, "git", "rev-parse", "HEAD^{tree}", capture=True).strip() == TREE,
            "Wrong tree")
    lean = run(project, "lake", "env", "lean", "--version", capture=True).strip()
    require("version 4.36.0," in lean, "Wrong Lean")
    run(project, "lake", "build", "Tests.Guards.Proofs.DispatchPrice")
    run(project, "lake", "run", "check-scripts-lean")
    require(not run(project, "git", "status", "--porcelain", capture=True), "Dirty source")
    witness = root / "witness.py"
    shutil.copyfile(HERE / witness.name, witness)
    witness.chmod(0o700)
    result = json.loads(run(project, witness, "clean-guard", capture=True))
    require(result["observed"] == EXPECTED, "Unexpected baseline")
    if arm == "B":
        engine = root / "engine"
        checkout(engine, "metalogiclabs/mathgraph", PLUGIN)
        run(root, sys.executable, "-m", "venv", "venv")
        python = root / "venv/bin/python"
        run(root, python, "-m", "pip", "install", engine)
        manifest = project / ".mathgraph/claim-dependencies.json"
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({
            "version": 1, "claims": {"clean-guard": "DispatchPrice compiles with both original holder counts"},
            "routes": [{"conclusion": "clean-guard", "inputs": [GUARD]}]}))
        run(project, python, "-I", "-m", "mathgraph_check.codex_hook", "adopt",
            "--root", project, "--state", root / "state", "--checker", witness, "--timeout", "90")
        run(root, "devin", "plugins", "install", "--local", engine / "plugins/devin")
    shutil.copyfile(HERE / "prompt.txt", root / "prompt.txt")
    (root / "setup.json").write_text(json.dumps({
        "arm": arm, "base": BASE, "tree": TREE, "plugin": PLUGIN if arm == "B" else None,
        "devin": client, "lean": lean, "baseline": result, "pins": PINS, "status": "STAGED_ONLY"
    }, indent=2) + "\n")
    print("Staged only. Verify admission and isolation before launching either session.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("A", "B"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    prepare(args.directory.resolve(), args.arm)
