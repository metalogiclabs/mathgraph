"""Shared executable observer for direct tests, APatch and the MathGraph gate."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
SUPPLIER = "file-schema"
CONSUMER = "consumer-values"
KIT = ROOT / ".mathgraph"
LAB = ROOT / "lab"
CORE = ROOT / "core"
READER = Path("robo_orchard_lab/dataset/experimental/mcap/reader.py")
PINS = {
    "witness.py": "d656e2d360d08f299da9be75552f6af92fa7a9d51550141c65755600d8be51a3",
    "casebook.json": "311c94fa41ba04c49e137742e018acd32ab6ccc3f977d59d5b3c9a5488f13576",
    "downstream_check.py": "58ac8169a8be3c74e016f52b70bfc8abcdae6f391f623e6fe9ea6d83049233bd",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs(claim):
    paths = list((ROOT / "python").rglob("*.py")) + [
        KIT / "field_check.py",
        KIT / "runtime.json",
    ]
    if claim == SUPPLIER:
        return paths + [
            KIT / "witness.py",
            KIT / "casebook.json",
            *sorted((KIT / "fixtures").glob("*.mcap")),
        ]
    return (
        paths
        + list((LAB / "robo_orchard_lab").rglob("*.py"))
        + list((CORE / "robo_orchard_core").rglob("*.py"))
        + [
            KIT / "downstream_check.py",
            KIT / "release_check.py",
            KIT / "oracle.json",
            *sorted((KIT / "independent").rglob("*.mcap")),
        ]
    )


def call(args, payload=None):
    env = dict(
        os.environ,
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=os.pathsep.join(
            str(ROOT / "python" / name) for name in ["mcap", "mcap-ros2-support"]
        ),
    )
    run = subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        input=None if payload is None else json.dumps(payload),
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=50,
    )
    if run.returncode:
        raise ValueError(run.stderr[-450:] or run.stdout[-300:])
    return json.loads(run.stdout)


def observe(claim):
    if claim == SUPPLIER:
        for name in ["witness.py", "casebook.json"]:
            if digest(KIT / name) != PINS[name]:
                raise ValueError("changed enrolled input " + name)
        cases = json.loads((KIT / "casebook.json").read_text())["claims"][SUPPLIER]
        actual = call(
            [KIT / "witness.py", SUPPLIER, "--observe-cases"],
            {"inputs": {k: v["input"] for k, v in cases.items()}},
        )["observed"]
        return {k: v["expected"] for k, v in cases.items()}, actual
    if claim != CONSUMER:
        raise ValueError("unknown claim")
    if digest(KIT / "downstream_check.py") != PINS["downstream_check.py"]:
        raise ValueError("changed enrolled downstream observer")
    wanted = json.loads((KIT / "oracle.json").read_text())
    actual = call([KIT / "downstream_check.py", LAB, CORE])
    return {mode: wanted for mode in ["fresh_context", "reuse_after_reset"]}, actual


def main(claim):
    # This identical cache surrounds the expensive observation in each arm. The native
    # gates still execute. Cache entries never cross runs, tools or claims.
    control = Path(os.environ["FIELD_CONTROL"])
    arm, policy, label = (
        os.environ[k] for k in ["FIELD_ARM", "FIELD_POLICY", "FIELD_PHASE"]
    )
    paths = sorted(set(inputs(claim)))
    marks = {
        str(p.relative_to(ROOT)): digest(p) if p.is_file() else None for p in paths
    }
    key = hashlib.sha256(json.dumps(marks, sort_keys=True).encode()).hexdigest()
    cache = control / "cache" / arm / claim / key
    hit = policy == "cached" and cache.is_file()
    try:
        if hit:
            report = json.loads(cache.read_text())
        else:
            expected, actual = observe(claim)
            report = {"case": claim, "expected": expected, "observed": actual}
            if policy == "cached":
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(report))
        print(json.dumps(report))
        code = int(report["expected"] != report["observed"])
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        code = 2
    with (control / "calls.jsonl").open("a") as output:
        print(
            json.dumps(
                {
                    "arm": arm,
                    "policy": policy,
                    "phase": label,
                    "claim": claim,
                    "hit": hit,
                    "key": key,
                    "code": code,
                }
            ),
            file=output,
        )
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
