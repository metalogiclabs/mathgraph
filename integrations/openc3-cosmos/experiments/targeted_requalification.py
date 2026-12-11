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



# Research-only: use exact source edits and actual baseline path observations to
# propose a narrower recheck set inside one shared file. Never publish reused PASS.
def run_behavioral(root, output, economic=False):
    import re
    import os
    import shutil

    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root), "evidence must be outside the subject")
    output.mkdir(parents=True, exist_ok=False)
    instrument(root, output)
    exporter = root / EXPORTER
    fixed_source = exporter.read_text()
    guard = "        if let Some(state) = states.iter().find(|state| state.frame() != frame) {"
    require(fixed_source.count(guard) == 1, "mixed guard anchor differs")
    observation = (
        '        eprintln!("MATHGRAPH_EXPORT_OBSERVATION explicit={} mixed={}", '
        'cfg.start_epoch.is_some(), states.iter().any(|state| state.frame() != frame));\n'
    )
    traced = fixed_source.replace(guard, observation + guard, 1)
    exporter.write_text(traced)
    checker = output / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" +
                       (Path(__file__).resolve().parents[3] /
                        "examples/nyx_native_witness.py").read_text())
    checker.chmod(0o755)
    state = output / "adoption"
    baseline = commit(root, "Pinned Nyx exporter observation instrumentation")
    acquisition_start = time.monotonic()
    hook.adopt(root, state, checker, 1600)
    acquisition_seconds = time.monotonic() - acquisition_start
    adoption = hook.read_json(state / "adoption.json")
    require(all(row["status"] == "PASS" for row in adoption["baseline"].values()),
            "instrumented native baseline must pass")
    logdir = output / "native-logs"
    baseline_logs = [json.loads(p.read_text()) for p in sorted(logdir.glob("*.json"))]
    require(len(baseline_logs) == len(CLAIMS) and
            {r["claim"] for r in baseline_logs} == set(CLAIMS) and
            all(r["source_commit"] == baseline and r["status"] == "PASS" for r in baseline_logs),
            "baseline native identity mismatch")
    pattern = r"MATHGRAPH_EXPORT_OBSERVATION explicit=(true|false) mixed=(true|false)"
    observations = {r["claim"]: re.findall(pattern, r["stdout"] + "\n" + r["stderr"])
                    for r in baseline_logs}
    # Frozen expected native witness call paths; a missing trace is not evidence
    # that a path is absent. The mixed witness also exports its uniform control.
    expected_paths = {
        "homogeneous": [("false", "false")],
        "mixed": [("false", "false"), ("false", "true")],
        "filtered": [("true", "false")],
    }
    require(all(sorted(observations[c]) == sorted(expected_paths[c]) for c in CLAIMS),
            "native path evidence does not match frozen witness scope")
    full_set = set(CLAIMS)
    all_pass = dict.fromkeys(CLAIMS, "PASS")
    # Only these exact guarded edits are candidates for narrowing. A rollback
    # outside the exact edit family falls back to the whole declared route.
    variants = [
        ("explicit-selection-frame-regression",
         traced.replace(guard,
             "        let frame = if cfg.start_epoch.is_some() { self.first().frame() } else { frame };\n" + guard, 1),
         0, {"filtered"}, {**all_pass, "filtered": "FAIL"}),
        ("mixed-guard-regression",
         traced.replace(guard, guard.replace("state.frame() != frame",
                                             "false && state.frame() != frame"), 1),
         1, {"mixed"}, {**all_pass, "mixed": "FAIL"}),
        ("unrecognized-historical-rollback",
         subprocess.check_output(["git", "-C", str(root), "show", OLD + ":" + EXPORTER]).decode(),
         None, full_set, {"homogeneous": "PASS", "mixed": "FAIL", "filtered": "FAIL"}),
    ]
    if economic:
        variants = [(
            "combined-explicit-and-mixed-regression",
            variants[0][1].replace(guard, guard.replace("state.frame() != frame",
                                                         "false && state.frame() != frame"), 1),
            (0, 1), {"filtered", "mixed"},
            {"homogeneous": "PASS", "mixed": "FAIL", "filtered": "FAIL"},
        )]
    report = {"status": "INCOMPLETE", "baseline": baseline, "upstream": FIXED,
              "baseline_paths": observations, "controls": {},
              "boundary": "Exact constructed edits in one instrumented Rust file, three fixed native witnesses; no general dependency completeness, unseen-edit or customer savings claim."}

    def persist():
        (output / "behavioral-comparison.json").write_text(json.dumps(report, indent=2) + "\n")

    def invoke(name, selected):
        before = set(logdir.glob("*.json"))
        start = time.monotonic()
        if selected == full_set:
            receipts = [hook.inspect_edit(state, {"hook_event_name": "Replay", "cwd": str(root),
                        "session_id": name}, replay=True)]
        else:
            receipts = [hook.inspect_edit(state, {"hook_event_name": "Replay", "cwd": str(root),
                        "session_id": name + "-" + cid}, replay=True, only=cid)
                        for cid in sorted(selected)]
        rows = {cid: row for receipt in receipts for cid, row in (receipt or {}).get("results", {}).items()}
        new = sorted(set(logdir.glob("*.json")) - before)
        records = [json.loads(p.read_text()) for p in new]
        require(set(rows) == selected and len(records) == len(selected) and
                {r["claim"] for r in records} == selected, "native execution membership differs")
        require(all(r["source_commit"] == git(root, "rev-parse", "HEAD") and
                    r["status"] == rows[r["claim"]]["status"] for r in records),
                "native identity or verdict mismatch")
        return {cid: row["status"] for cid, row in rows.items()}, {
            "receipts": receipts, "executions": len(records),
            "seconds": time.monotonic() - start, "logs": [p.name for p in new]}

    persist()
    refs = []
    for index, (name, candidate, coordinate, expected_selection, expected_verdicts) in enumerate(variants):
        git(root, "checkout", "--detach", baseline)
        require(exporter.read_text() == traced and candidate != traced,
                "unexpected source or no-op edit")
        exporter.write_text(candidate)
        revision = commit(root, "Constructed behavioral control: " + name)
        require(git(root, "diff", "--name-only", baseline, revision).splitlines() == [EXPORTER],
                "control changes more than the exporter")
        require(not git(root, "status", "--porcelain"), "dirty candidate")
        ref = "refs/heads/behavioral-" + name
        git(root, "update-ref", ref, revision)
        refs.append(ref)
        impact = hook.trace(state)
        require(impact["status"] == "TRACED" and
                {r["id"]: r["status"] for r in impact["claims"]} ==
                dict.fromkeys(CLAIMS, RECHECK), "shared-source fallback must recheck all")
        # Selection is fixed BEFORE either fresh result. Exact guarded edit
        # families use the corresponding baseline path coordinate; all other
        # edits conservatively select every witness.
        def select():
            coordinates = coordinate if isinstance(coordinate, tuple) else (coordinate,)
            return (full_set if coordinate is None else
                    {cid for cid, paths in observations.items()
                     if any(path[k] == "true" for path in paths for k in coordinates)})
        predicted = select()
        require(predicted == expected_selection, "prospective selection differs")
        row = {"revision": revision, "source_sha256": hashlib.sha256(exporter.read_bytes()).hexdigest(),
               "changed_path": EXPORTER, "candidate_coordinate": coordinate,
               "selected_before_replay": sorted(predicted),
               "declared_path_filter_selection": sorted(full_set),
               "patch": git(root, "diff", baseline, revision, "--", EXPORTER)}
        report["controls"][name] = row
        persist()
        if economic:
            # A reviewed ledger receives the same predeclared subset, not oracle results.
            # Every arm begins from an independent byte-identical baseline target copy.
            # Snapshot preparation is reported separately and charged in trial totals.
            target = Path(os.environ.get("CARGO_TARGET_DIR", str(root / "target"))).resolve()
            require(target.is_dir(), "baseline build target missing")
            snapshot_root = output / "build-snapshots"
            snapshot_root.mkdir()
            def manifest(directory):
                entries = {}
                for path in sorted(directory.rglob("*")):
                    key = str(path.relative_to(directory))
                    if path.is_symlink():
                        entries[key] = ["link", os.readlink(path)]
                    elif path.is_file():
                        with path.open("rb") as stream:
                            entries[key] = ["file", hashlib.file_digest(stream, "sha256").hexdigest()]
                return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
            baseline_digest = manifest(target)
            row["baseline_target_manifest"] = baseline_digest
            row["baseline_acquisition_seconds"] = acquisition_seconds
            row["orders"] = []
            for order in (("full", "selective", "ledger"), ("ledger", "selective", "full")):
                trial = {"order": order, "arms": {}}
                row["orders"].append(trial)
                for arm in order:
                    # Restore the original target path for Cargo fingerprint compatibility.
                    # Move the original aside without changing its contents.
                    saved = snapshot_root / "original"
                    start = time.monotonic()
                    target.rename(saved)
                    try:
                        shutil.copytree(saved, target, symlinks=True, copy_function=shutil.copy2)
                        require(manifest(target) == baseline_digest, "build snapshot bytes differ")
                        setup = time.monotonic() - start
                        start = time.monotonic()
                        chosen = full_set if arm == "full" else (select() if arm == "selective" else expected_selection)
                        selection_seconds = time.monotonic() - start
                        verdicts, meta = invoke(name + "-" + str(len(row["orders"])) + "-" + arm, chosen)
                        require(verdicts == {cid: expected_verdicts[cid] for cid in chosen},
                                "economic arm verdict differs")
                        require(all(expected_verdicts[cid] == adoption["baseline"][cid]["status"]
                                    for cid in full_set - chosen), "unsafe omission")
                        require(not git(root, "status", "--porcelain"), "dirty economic source")
                        trial["arms"][arm] = {"verdicts": verdicts, "native": meta,
                            "snapshot_seconds": setup, "selection_seconds": selection_seconds,
                            "charged_trial_seconds": setup + selection_seconds + meta["seconds"]}
                        persist()
                    finally:
                        if target.exists():
                            shutil.rmtree(target)
                        saved.rename(target)
                require(trial["arms"]["full"]["verdicts"] == expected_verdicts,
                        "full oracle differs")
            row["economic_boundary"] = "Constructed combined mutation; equal byte manifests, OS cache not controlled; human acquisition and maintenance unmeasured."
            row["economic_status"] = "MEASURED_BOUNDED"
            persist()
            continue
        # Alternating order is descriptive; counts, not elapsed time, are primary.
        if index % 2:
            full, full_meta = invoke(name + "-full", full_set)
            selective, selective_meta = invoke(name + "-selective", predicted)
        else:
            selective, selective_meta = invoke(name + "-selective", predicted)
            full, full_meta = invoke(name + "-full", full_set)
        row.update(full_verdicts=full, selective_verdicts=selective,
                   full=full_meta, selective=selective_meta)
        persist()
        require(full == expected_verdicts, "native control did not reproduce expected failures")
        require(selective == {cid: full[cid] for cid in predicted}, "selective verdict mismatch")
        omitted = full_set - predicted
        require(all(full[cid] == adoption["baseline"][cid]["status"] for cid in omitted),
                "unsafe omitted verdict change")
        require(not git(root, "status", "--porcelain"), "source changed during replay")
        row["omitted_oracle_checked"] = sorted(omitted)
        persist()
    bundle = output / "consumer.bundle"
    git(root, "bundle", "create", str(bundle), *refs, "^" + FIXED)
    git(root, "bundle", "verify", str(bundle))
    report["consumer_bundle_sha256"] = hashlib.sha256(bundle.read_bytes()).hexdigest()
    if economic:
        report["status"] = "BOUNDED_ECONOMIC_COMPARISON_PASS"
        persist()
        print(json.dumps(report, indent=2))
        return
    report["full_executions"] = sum(r["full"]["executions"] for r in report["controls"].values())
    report["selective_executions"] = sum(r["selective"]["executions"] for r in report["controls"].values())
    require(report["full_executions"] == 9 and report["selective_executions"] == 5,
            "frozen invocation targets not met")
    report["status"] = "BOUNDED_BEHAVIORAL_CONTROL_PASS"
    persist()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run_behavioral(args.root, args.output, economic=True)
