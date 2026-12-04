"""Score consecutive boltons releases with the frozen public-call generator."""

import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from mathgraph_check import casebook

HERE = Path(__file__).resolve().parent
GEN = HERE.parent / "signature-transfer/call_forms.py"
HEAD = "d31d821d56c8f7756af9c30a864077f2e5855321"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def releases(repo):
    tag_to_sha = {}
    for tag in git(repo, "tag", "--list").decode().splitlines():
        if re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", tag):
            sha = git(repo, "rev-parse", tag + "^{commit}").decode().strip()
            tag_to_sha.setdefault(sha, tag)
    ancestry = git(repo, "rev-list", "--first-parent", HEAD).decode().splitlines()
    selected = [(sha, tag_to_sha[sha]) for sha in ancestry if sha in tag_to_sha][:4]
    assert len(selected) == 4
    return list(reversed(selected))


def functions(root):
    module = ast.parse((root / "boltons/iterutils.py").read_bytes())
    return {
        n.name: ast.dump(n)
        for n in module.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not n.name.startswith("_")
    }


def analyze(name, old, new):
    def command(mode, root):
        return [
            sys.executable,
            "-IB",
            str(GEN),
            mode,
            str(root),
            "boltons.iterutils",
            name,
        ]

    try:
        p = subprocess.run(
            command("discover", old), capture_output=True, text=True, timeout=25
        )
        if p.returncode:
            return {
                "status": "UNKNOWN",
                "reason": "baseline discovery failed",
                "cases": 0,
            }
        cases = json.loads(p.stdout)
        if not cases:
            return {
                "status": "UNKNOWN",
                "reason": "no retained literal example",
                "cases": 0,
            }
        rows = {}
        for label, root in (("old", old), ("new", new)):
            script = root / ".probe-public-forms"
            script.write_text(
                "#!/bin/sh\nexec " + shlex.join(command("observe", root)) + "\n"
            )
            script.chmod(0o755)
            rows[label] = casebook.observe(root, script, name, cases, 25)
        status = rows["new"]["status"] if rows["old"]["status"] == "PASS" else "UNKNOWN"
        return {
            "status": status,
            "cases": len(cases),
            "baseline": rows["old"],
            "candidate": rows["new"],
            "casebook": cases,
        }
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "UNKNOWN", "reason": type(exc).__name__, "cases": 0}


def module_tests(root):
    result = root / "report.xml"
    p = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-q",
            "tests/test_iterutils.py",
            "--junitxml",
            str(result),
        ],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env={
            **os.environ,
            "PYTHONPATH": str(root),
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        },
        text=True,
        timeout=120,
    )
    counts = {k: 0 for k in ["tests", "failures", "errors", "skipped"]}
    if result.exists():
        for suite in ET.parse(result).getroot().iter("testsuite"):
            for k in counts:
                counts[k] += int(suite.get(k, 0))
    status = (
        "PASS"
        if p.returncode == 0 and counts["tests"] > counts["skipped"]
        else "UNKNOWN"
    )
    if p.returncode == 1 and counts["failures"]:
        status = "FAIL"
    return {"status": status, **counts}


def run(repo, output):
    pins = releases(repo)
    output.mkdir(parents=True, exist_ok=True)
    summary = {
        "head": HEAD,
        "generator_sha256": sha256(GEN.read_bytes()).hexdigest(),
        "pins": dict((tag, sha) for sha, tag in pins),
        "pairs": [],
    }
    with TemporaryDirectory() as tmp:
        roots = []
        for sha, tag in pins:
            root = Path(tmp) / tag
            root.mkdir()
            archive = git(repo, "archive", sha, "boltons", "tests")
            with tarfile.open(fileobj=BytesIO(archive)) as tar:
                tar.extractall(root, filter="data")
            roots.append(root)
        for old, new in zip(roots, roots[1:]):
            before, after = functions(old), functions(new)
            changed = sorted(k for k in before if before[k] != after.get(k))
            results = {k: analyze(k, old, new) for k in changed}
            name = old.name + "-to-" + new.name
            (output / (name + ".json")).write_text(json.dumps(results, indent=2) + "\n")
            row = {
                "pair": name,
                "added": sorted(after.keys() - before.keys()),
                "module_tests": module_tests(new),
                "changed": {
                    k: {
                        "status": v["status"],
                        "cases": v["cases"],
                        **({"reason": v["reason"]} if "reason" in v else {}),
                    }
                    for k, v in results.items()
                },
            }
            summary["pairs"].append(row)
            print(json.dumps(row), flush=True)
    (output / "transfer.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
