"""Replay every upstream development revision between the pinned baseline and reversal."""

import argparse
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gate import compare
from mathgraph_check import casebook

BASE = "b4e68d645a9815056678fa1795423eb18c6a2d44"
END = "53294a2cd4368a7c0fc20a8d5030c81e9e023028"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def code_arguments(mode, root):
    return [
        sys.executable,
        "-IB",
        str(HERE / "call_forms.py"),
        mode,
        str(root),
        "more_itertools",
        "windowed",
    ]


def inspect_cases(root, cases):
    if not cases:
        return {"status": "UNKNOWN", "reason": "no retained examples"}, "UNKNOWN"
    command = code_arguments("observe", root)
    observer = root / ".observe-call-forms"
    observer.write_text("#!/bin/sh\nexec " + shlex.join(command) + "\n")
    observer.chmod(0o755)
    native = casebook.observe(root, observer, "public-calling-convention", cases, 40)
    response = subprocess.run(
        command,
        input=json.dumps(
            {"inputs": {key: case["input"] for key, case in cases.items()}}
        ),
        capture_output=True,
        text=True,
        timeout=40,
    )
    direct = "UNKNOWN"
    if not response.returncode:
        values = json.loads(response.stdout)["observed"]
        if values.keys() == cases.keys():
            direct = (
                "PASS"
                if all(
                    json.dumps(values[k], sort_keys=True)
                    == json.dumps(v["expected"], sort_keys=True)
                    for k, v in cases.items()
                )
                else "FAIL"
            )
    assert direct == native["status"]
    return native, direct


def matched_apatch(root, cases_file, apatch):
    command = [
        sys.executable,
        "-IB",
        str(HERE / "matched_gate.py"),
        str(cases_file),
        str(root),
    ]
    spec = root / "docs/specs/SPEC-MAINT.md"
    spec.write_text(
        "# SPEC-MAINT\n\n## R1 Generated public call forms\nverify: "
        + shlex.join(command)
        + "\n"
    )
    result = subprocess.run(
        [
            apatch,
            "conformance",
            "gate",
            "--live",
            "--blocking",
            "--json",
            "--target-dir",
            str(root),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=60,
    )
    data = json.loads(result.stdout)
    if data.get("verified_live") != 1:
        return "UNKNOWN"
    return "PASS" if result.returncode == 0 and data["contract_holds"] else "FAIL"


def independent(root):
    script = """import json, sys
sys.path.insert(0, sys.argv[1])
from more_itertools import windowed
def measure(operation, expected):
    try:
        observed = operation()
        return {"expected": expected, "observed": observed, "holds": observed == expected}
    except Exception as exc:
        return {"expected": expected, "raised": type(exc).__name__, "detail": str(exc), "holds": False}

data = [2, 8, 3, 7, 1, 9]
wanted = [data[i:i+3] for i in range(len(data)-2)]
keyword = measure(lambda: [list(row) for row in windowed(seq=data, n=3)], wanted)
short_next = measure(lambda: list(next(windowed([7, 4], 4))), [7, 4, None, None])
print(json.dumps({"keyword": keyword, "padded_next": short_next}))
"""
    return json.loads(
        subprocess.check_output(
            [sys.executable, "-IB", "-c", script, root], text=True, timeout=20
        )
    )


def run(repo, apatch, out):
    out.mkdir(parents=True, exist_ok=True)
    revisions = (
        git(repo, "rev-list", "--first-parent", "--reverse", BASE + ".." + END)
        .decode()
        .split()
    )
    assert len(revisions) == 7 and revisions[-1] == END
    rows = []
    with TemporaryDirectory() as temp:
        base = Path(temp) / "base"
        base.mkdir()
        # Restore only Git-tracked regular files. No project code is run to export the revision.
        for entry in (
            git(repo, "ls-tree", "-r", BASE, "tests", "more_itertools")
            .decode()
            .splitlines()
        ):
            meta, name = entry.split("\t", 1)
            mode = meta.split()[0]
            assert mode in ("100644", "100755")
            dest = base / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(git(repo, "show", BASE + ":" + name))
            dest.chmod(int(mode, 8) & 0o777)
        cases = json.loads(
            subprocess.check_output(code_arguments("discover", base), timeout=40)
        )
        (out / "derived-cases.json").write_text(json.dumps(cases, indent=2) + "\n")
        assert cases and all(x["holds"] for x in independent(base).values())
        calibration, _ = inspect_cases(base, cases)
        assert calibration["status"] == "PASS"
        model = Path(temp) / "model"
        shutil.copytree(base, model)
        patch = (HERE.parent / "repairs/window.patch").read_bytes()
        assert (
            hashlib.sha256(patch).hexdigest()
            == "0116f19b38989a33dff2a18e0be6cf74a7263f528a507b1b773aefb3554854f1"
        )
        subprocess.run(
            ["git", "apply", "--whitespace=nowarn", "-"],
            cwd=model,
            input=patch,
            check=True,
        )
        model_status, direct = inspect_cases(model, cases)
        model_witness = independent(model)
        for sha in revisions:
            root = Path(temp) / sha
            shutil.copytree(base, root)
            # Stage all production and type-stub changes against the frozen parent tests.
            names = (
                git(repo, "diff", "--name-only", BASE, sha, "--", "more_itertools")
                .decode()
                .splitlines()
            )
            assert names and set(names) <= {
                "more_itertools/more.py",
                "more_itertools/more.pyi",
            }, (sha, names)
            for name in names:
                (root / name).write_bytes(git(repo, "show", sha + ":" + name))
            original = compare(base, root, "window", apatch)
            native, equal = inspect_cases(root, cases)
            matched = matched_apatch(root, out / "derived-cases.json", apatch)
            assert matched == equal
            witness = independent(root)
            row = {
                "sha": sha,
                "subject": git(repo, "show", "-s", "--format=%s", sha).decode().strip(),
                "inherited": original["inherited"],
                "ordinary": original["ordinary"],
                "apatch": original["apatch"],
                "apatch_live": original["apatch_live"],
                "caller_gate": original["mathgraph"],
                "traced_cases": original["selected_cases"],
                "traced_passed": original["observations"]["passed"],
                "untraced": original["gaps"],
                "public_call_forms": native["status"],
                "passed": native["passed"],
                "total": native["total"],
                "direct_with_same_cases": equal,
                "apatch_with_same_cases": matched,
                "independent": witness,
            }
            rows.append(row)
            (out / (sha + ".json")).write_text(
                json.dumps(
                    {"row": row, "call_forms": native, "registered_callers": original},
                    indent=2,
                )
                + "\n"
            )
            print(
                sha[:8],
                original["ordinary"],
                original["apatch"],
                original["mathgraph"],
                native["status"],
                native["passed"],
                native["total"],
                {k: v["holds"] for k, v in witness.items()},
                flush=True,
            )
    summary = {
        "base": BASE,
        "end": END,
        "calibration": calibration,
        "model": {
            "observations": model_status,
            "direct": direct,
            "independent": model_witness,
        },
        "rows": rows,
    }
    (out / "history.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("apatch")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.upstream.resolve(), str(Path(args.apatch).resolve()), args.out.resolve())
