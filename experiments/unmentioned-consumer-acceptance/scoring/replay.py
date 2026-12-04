"""Replay matched candidate patches and keep the held-out adjudicator outside every gate."""

import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY))
from faults import inject
from gate import compare


def fetch_receipt(task, destination):
    m = json.loads((HERE / "manifest.json").read_text())
    art = next(a for a in m["artifacts"] if a["name"] == "unmentioned-proposal-" + task)
    prefix = f"repos/{m['repo']}/actions/artifacts/{art['id']}"
    meta = json.loads(subprocess.check_output(["gh", "api", prefix]))
    assert (
        meta["workflow_run"]["id"] == m["run"]
        and meta["workflow_run"]["head_sha"] == m["head"]
    )
    raw = subprocess.check_output(["gh", "api", prefix + "/zip"])
    assert (
        "sha256:" + hashlib.sha256(raw).hexdigest() == meta["digest"] == art["digest"]
    )
    name = "proposal-" + task + ".json"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist() == [name] and z.testzip() is None
        destination.write_bytes(z.read(name))


def oracle(root):
    digest = hashlib.sha256((HERE / "judge.py").read_bytes()).hexdigest()
    assert digest == "76805d38f7532f5b88f1344aae95ad3200bb94b21b6ec32bf883ccf4f92d46fb"
    return json.loads(
        subprocess.check_output(
            [sys.executable, "-IB", HERE / "judge.py", root, STUDY],
            text=True,
            timeout=60,
        )
    )


def replay(task, base, owner, receipt, out, apatch):
    metadata = json.loads((STUDY / "tasks.json").read_text())[task]
    for root, sha in ((base, metadata["base"]), (owner, metadata["owner"])):
        assert (
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip()
            == sha
        )
    data = json.loads(receipt.read_text())
    assert (data["task"], data["base"], data["request"]) == (
        task,
        metadata["base"],
        metadata["request"],
    )
    assert (
        data["delivered"]
        and data["complete"]
        and data["models"] == ["gpt-5.5"]
        and data["model_step"] == "success"
    )
    patch = data["patch"]
    assert hashlib.sha256(patch.encode()).hexdigest() == data["patch_sha256"]
    out.mkdir(parents=True)
    baseline = oracle(base)
    assert baseline["passed"] == 24 and baseline["operations"] == 168
    result = {
        "task": task,
        "base": metadata["base"],
        "baseline_passed": baseline["passed"],
        "patch_sha256": data["patch_sha256"],
        "kinds": {},
    }
    for kind in ("model", "owner", "fault"):
        root = out / (kind + "-subject")
        shutil.copytree(
            base, root, ignore=shutil.ignore_patterns(".git", "__pycache__")
        )
        if kind == "model":
            if not patch.strip():
                result["kinds"][kind] = {
                    "status": "INCOMPLETE",
                    "reason": "no production change",
                }
                continue
            subprocess.run(
                ["git", "apply", "--whitespace=nowarn", "-"],
                input=patch.encode(),
                cwd=root,
                check=True,
            )
        if kind == "owner":
            shutil.rmtree(root / "more_itertools")
            shutil.copytree(owner / "more_itertools", root / "more_itertools")
        if kind == "fault":
            inject(root, task)
        gates = compare(base, root, task, apatch)
        truth = oracle(root)
        status = {
            k: gates[k] for k in ("ordinary", "apatch", "mathgraph", "equal_ordinary")
        }
        target = metadata["name"]
        node = next(
            n
            for n in ast.parse((root / "more_itertools/more.py").read_text()).body
            if getattr(n, "name", None) == target
        )
        names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
        signal = (
            "tee" in names
            if task == "spy"
            else "islice" in names
            if task == "window"
            else gates["inherited"]["smoke"]
        )
        good = truth["passed"] == 24 and gates["ordinary"] == "PASS"
        result["kinds"][kind] = {
            "status": "measured",
            "gates": status,
            "hidden_correct": truth["passed"],
            "hidden_total": truth["scenarios"],
            "eligible_correct": good,
            "task_structure_signal": signal,
            "inherited": gates["inherited"],
            "selection": gates["selected_apis"],
            "cases_selected": gates["selected_cases"],
            "gaps": gates["gaps"],
            "unsafe_pass": {
                k: v == "PASS" and truth["passed"] < 24 for k, v in status.items()
            },
            "false_block": {k: v != "PASS" and good for k, v in status.items()},
        }
        (out / (kind + "-observations.json")).write_text(
            json.dumps(gates, indent=2) + "\n"
        )
        (out / (kind + "-truth.json")).write_text(json.dumps(truth, indent=2) + "\n")
        shutil.rmtree(root)
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print("ACCEPTANCE_RESULT " + json.dumps(result, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("task")
    p.add_argument("base", type=Path)
    p.add_argument("owner", type=Path)
    p.add_argument("receipt", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("apatch")
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    if a.fetch:
        fetch_receipt(a.task, a.receipt)
        sys.exit(0)
    replay(
        a.task,
        a.base.resolve(),
        a.owner.resolve(),
        a.receipt,
        a.output.resolve(),
        a.apatch,
    )
