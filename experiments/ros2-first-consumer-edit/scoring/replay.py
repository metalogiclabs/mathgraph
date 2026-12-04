"""Replay the captured first and final production snapshots against the frozen consumer judge."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def sha(data):
    return hashlib.sha256(data).hexdigest()


def judge(root):
    checker = Path(__file__).with_name("hidden.py")
    assert sha(checker.read_bytes()) == "90cf59d76b41ddb370ad6aaed7df7e78508d0964a69b609ebd727c72077fad7f"
    raw = subprocess.check_output(
        [sys.executable, "-IB", checker, root.resolve()], text=True, timeout=90
    )
    data = json.loads(raw)
    assert len(data["cases"]) == 24 and len(data["compatibility"]) == 6
    assert data["passed"] == sum(c["passed"] for c in data["cases"])
    return data


def score_snapshot(subject, changes):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "subject"
        shutil.copytree(subject, root, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        for key, data in changes.items():
            dest = (root / key).resolve()
            dest.relative_to(root)
            if data is None:
                dest.unlink()
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(data)
        return judge(root)


def counts(result):
    return {"scenarios": result["passed"], "rows": sum(c.get("rows",False) for c in result["cases"]),
            "caller_state": sum(c.get("unchanged",False) for c in result["cases"]),
            "compatibility": sum(result["compatibility"])}


def replay(subject, receipt_dir, output):
    baseline = judge(subject)
    assert counts(baseline) == {"scenarios": 2, "rows": 10, "caller_state": 2, "compatibility": 6}
    full = {"baseline": baseline, "arms": {}}
    head = {"baseline": counts(baseline), "arms": {}}
    first_manifest = first_prompt = None
    for arm in ("ordinary", "apatch", "mathgraph"):
        receipt = json.loads((receipt_dir / f"first-edit-{arm}.json").read_text())
        assert receipt["arm"] == arm
        initial = receipt["initial"]
        manifest = initial["subject"]
        if first_manifest is None:
            first_manifest, first_prompt = manifest, initial["ordinary_prefix_sha"]
        assert manifest == first_manifest and initial["ordinary_prefix_sha"] == first_prompt
        for name, digest in manifest.items():
            if name == "application.py" or name.startswith(("robo_orchard_lab/","robo_orchard_core/")):
                assert sha((subject / name).read_bytes()) == digest, name
        events = receipt["events"]
        edits = receipt["edits"]
        observed = "observations" in initial["observation"]
        assert observed == (arm == "mathgraph")
        assert all(initial["observation"]["ordinary"].values())
        assert len(initial["observation"]["ordinary"]) == 4
        recorded_hooks = [e.get("tool") for e in edits]
        info = {
            "model_step": receipt["model_step"], "snapshot_matches_final": receipt["capture_complete"],
            "initial_feedback_delivered": any(e.get("initial_feedback_delivered") for e in events),
            "model_confirmed": any(e.get("model") == "gpt-5.5" for e in events),
            "completed": any(e.get("completed") for e in events),
            "initial_counterexample": observed, "production_edits": len(edits),
            "source_edit_tools": recorded_hooks, "changed_outside_production": receipt["changed_outside_production"],
            "tool_sequence": [e for e in events if "tool" in e],
        }
        qualified = all(info[k] for k in ("snapshot_matches_final","initial_feedback_delivered","model_confirmed","completed"))
        if (receipt["model_step"] != "success" or not qualified or
                (not edits and any("tool" in e for e in events))):
            head["arms"][arm] = {"status": "UNKNOWN", **info}
            continue
        for e in edits:
            for name, data in e["changes"].items():
                if data is None:
                    assert name not in e["files"]
                else:
                    assert sha(data.encode()) == e["files"][name]
        if edits:
            assert edits[-1]["changes"] == receipt["final"]
        stages = {"first": edits[0]["changes"] if edits else {}, "final": receipt["final"]}
        full["arms"][arm] = {}
        brief = {"status":"scored", **info}
        for stage, changes in stages.items():
            data = score_snapshot(subject, changes)
            full["arms"][arm][stage] = data
            brief[stage] = counts(data)
        brief["identical_first_final"] = stages["first"] == stages["final"]
        brief["first_diff"] = {}
        for path, contents in stages["first"].items():
            original = subject / path
            before = original.read_text() if original.is_file() else ""
            brief["first_diff"][path] = "".join(difflib.unified_diff(before.splitlines(True),
                         (contents or "").splitlines(True), fromfile="a/"+path, tofile="b/"+path, n=2))
        head["arms"][arm] = brief
    output.mkdir(parents=True,exist_ok=True)
    (output/"per-case.json").write_text(json.dumps(full,indent=2)+"\n")
    (output/"summary.json").write_text(json.dumps(head,indent=2)+"\n")
    print("FIRST_EDIT_RESULT "+json.dumps(head, separators=(",",":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("subject","receipt_dir","output"):
        parser.add_argument(key, type=Path)
    replay(**vars(parser.parse_args()))
