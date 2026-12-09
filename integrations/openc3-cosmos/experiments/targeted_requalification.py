"""Compare existing MathGraph selective recheck with full native Nyx replay.

Development controls only. No inferred PASS is published to COSMOS or the
assurance service. The adopted input model is deliberately unchanged.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from mathgraph_check import codex_hook as hook
from mathgraph_check.claim_impact import INTACT, RECHECK
from mathgraph_check.nyx_native import (
    CLAIMS, FIXED, OLD, EXPORTER, commit, git, instrument, require,
)


def run(root, output):
    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root), "evidence must be outside the subject")
    output.mkdir(parents=True, exist_ok=False)
    instrument(root, output)
    checker = output / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" +
                       (Path(__file__).resolve().parents[3] /
                        "examples/nyx_native_witness.py").read_text())
    checker.chmod(0o755)
    state = output / "adoption"
    baseline = commit(root, "Instrument pinned Nyx repair for targeted requalification")
    hook.adopt(root, state, checker, 1600)
    baseline_receipt = hook.read_json(state / "adoption.json")
    require(all(row["status"] == "PASS" for row in baseline_receipt["baseline"].values()),
            "fresh passing adoption required")
    (output / "baseline-adoption.json").write_text(json.dumps(baseline_receipt, indent=2) + "\n")

    logdir = output / "native-logs"
    def logs():
        return set(logdir.glob("*.json"))
    def invoke(session, replay):
        before = logs()
        start = time.monotonic()
        receipt = hook.inspect_edit(
            state, {"hook_event_name": "Replay" if replay else "PostToolUse",
                    "cwd": str(root), "session_id": session}, replay=replay)
        elapsed = time.monotonic() - start
        new = sorted(logs() - before)
        records = [json.loads(path.read_text()) for path in new]
        rows = (receipt or {}).get("results", {})
        require(len(new) == len(rows) == len({r["claim"] for r in records}),
                "native witness count differs from reported execution")
        require({r["claim"]: r["status"] for r in records} ==
                {cid: row["status"] for cid, row in rows.items()},
                "native witness verdict differs from receipt")
        require(all(r["source_commit"] == git(root, "rev-parse", "HEAD") for r in records),
                "native witness source identity differs")
        return rows, {"receipt": receipt, "seconds": elapsed,
                      "executions": len(new), "logs": [p.name for p in new]}

    all_pass = dict.fromkeys(CLAIMS, "PASS")
    controls = [
        ("unrelated-documentation", set(), all_pass),
        ("filtered-case-formatting", {"filtered"}, all_pass),
        ("shared-exporter-regression", set(CLAIMS),
         {"homogeneous": "PASS", "mixed": "FAIL", "filtered": "FAIL"}),
    ]
    report = {"status": "INCOMPLETE", "baseline": baseline,
              "upstream": FIXED, "controls": {},
              "boundary": "Known development controls; declared dependencies only; no current COSMOS PASS or customer savings claim."}
    def persist():
        (output / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    persist()
    refs = []
    for index, (name, selected, expected) in enumerate(controls):
        git(root, "checkout", "--detach", baseline)
        if name == "unrelated-documentation":
            path = "MATHGRAPH_REQUALIFICATION_CONTROL.md"
            (root / path).write_text("Unrelated documentation control.\n")
            git(root, "add", "--", path)
        elif name == "filtered-case-formatting":
            path = ".mathgraph/nyx-cases/filtered.json"
            original = (root / path).read_bytes()
            (root / path).write_bytes(original + b"\n")
            require(json.loads(original) == json.loads((root / path).read_bytes()),
                    "formatting control changed case semantics")
        else:
            path = EXPORTER
            (root / path).write_bytes(subprocess.check_output(
                ["git", "-C", str(root), "show", OLD + ":" + EXPORTER]))
        revision = commit(root, "Requalification control: " + name)
        require(git(root, "diff", "--name-only", baseline, revision).splitlines() == [path],
                "control differs from baseline in more than its frozen path")
        require(not git(root, "status", "--porcelain"), "dirty control source")
        ref = "refs/heads/requalification-" + name
        git(root, "update-ref", ref, revision)
        refs.append(ref)
        trace = hook.trace(state)
        require(trace["status"] == "TRACED", "adopted controller changed")
        require({r["id"]: r["status"] for r in trace["claims"]} ==
                {cid: RECHECK if cid in selected else INTACT for cid in CLAIMS},
                "unexpected declared impact membership")
        # Alternate arm order. Invocation count is primary; time is descriptive only.
        if index % 2:
            full, full_meta = invoke(name + "-full", True)
            partial, partial_meta = invoke(name + "-selective", False)
        else:
            partial, partial_meta = invoke(name + "-selective", False)
            full, full_meta = invoke(name + "-full", True)
        actual = {cid: row["status"] for cid, row in full.items()}
        require(set(partial) == selected, "selective arm omitted or added a required replay")
        require(actual == expected, "full native control did not reproduce its expected verdicts")
        require(all(row["status"] == actual[cid] for cid, row in partial.items()),
                "selective and full native observations disagree")
        # Omitted observations are compared with the full oracle, not issued as PASS.
        require(all(actual[cid] == baseline_receipt["baseline"][cid]["status"]
                    for cid in set(CLAIMS) - selected),
                "a proposed evidence reuse missed a native verdict change")
        require(not git(root, "status", "--porcelain"), "source changed during replay")
        report["controls"][name] = {
            "revision": revision, "changed_path": path, "declared_impact": trace,
            "recommended_rechecks": sorted(selected), "full_verdicts": actual,
            "selective": partial_meta, "full": full_meta,
            "unobserved_in_selective_arm": sorted(set(CLAIMS) - selected)}
        persist()
    bundle = output / "consumer.bundle"
    git(root, "bundle", "create", str(bundle), *refs, "^" + FIXED)
    git(root, "bundle", "verify", str(bundle))
    report["consumer_bundle_sha256"] = hashlib.sha256(bundle.read_bytes()).hexdigest()
    report["selective_executions"] = sum(c["selective"]["executions"] for c in report["controls"].values())
    report["full_executions"] = sum(c["full"]["executions"] for c in report["controls"].values())
    report["status"] = "BOUNDED_CONTROL_PASS"
    persist()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.output)
