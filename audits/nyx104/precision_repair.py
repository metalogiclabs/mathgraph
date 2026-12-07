"""Qualify a proposed precision contract using the existing native audit and service.

Use a disposable Nyx checkout pinned by native.py; generated evidence stays outside Git.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import threading

import native
from precision_witness import GROUPS, classify
from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server
from mathgraph_check.assurance_store import verify_export

HERE = Path(__file__).parent
demo = native.demo


def prepare(root):
    """Extend the existing locked independent consumer, without a second engine."""
    consumer = root / ".mathgraph/native"
    shutil.copyfile(HERE / "epoch_fidelity.rs", consumer / "epoch_fidelity.rs")
    shutil.copyfile(root / demo.TEST, consumer / "frame_fidelity.rs")
    manifest = consumer / "Cargo.toml"
    text = manifest.read_text()
    if '\narrow = "59.0.0"' not in text:
        text = text.replace('rstest = "0.26.1"', 'rstest = "0.26.1"\narrow = "59.0.0"\nparquet = { version = "59.0.0", default-features = false, features = ["arrow", "zstd"] }')
    for group in ("epoch_fidelity", "frame_fidelity"):
        if f'name = "{group}"' not in text:
            text += f'\n[[test]]\nname = "{group}"\npath = "{group}.rs"\n'
    manifest.write_text(text)
    lock = consumer / "Cargo.lock"
    text = lock.read_text()
    old = 'name = "mathgraph-nyx-audit"\nversion = "0.1.0"\ndependencies = [\n "anise",\n "nyx-space",'
    new = 'name = "mathgraph-nyx-audit"\nversion = "0.1.0"\ndependencies = [\n "anise",\n "arrow",\n "nyx-space",\n "parquet",'
    if old in text:
        text = text.replace(old, new, 1)
    elif new not in text:
        raise ValueError("consumer lock identity changed")
    lock.write_text(text)
    declaration = {"version": 1, "claims": {
        "ordinary": "Exact selected Parquet epochs, frames and Cartesian components across 32 two-row inputs.",
        "ric": "Exact RIC-difference Parquet epochs for eight selected fractional inputs.",
        "legacy": "The selected legacy six-digit Parquet file remains readable.",
        "frames": "Three original frame-preservation/rejection controls pass.",
        "roundtrip": "Nine selected native round-trip controls pass."}, "routes": []}
    for claim in GROUPS:
        declaration["routes"].append({"conclusion": claim, "inputs": ["nyx-core/src/", "nyx-core/Cargo.toml",
            "Cargo.toml", "Cargo.lock", ".mathgraph/native/"]})
    (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(declaration, indent=2) + "\n")


def run(root, out, original=None):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("evidence must remain outside source")
    out.mkdir(parents=True, exist_ok=False)
    if original is None:
        original = out / "original"
        native.run(root, original, HERE / "Cargo.lock")
    else:
        original = original.resolve()
        receipt = json.loads((original / "epoch-precision.json").read_text())
        if demo.git(root, "rev-parse", "HEAD") != receipt["consumer_commit"]:
            raise ValueError("source differs from original evidence")
    original_result = native.verify_artifacts(original)
    if demo.git(root, "hash-object", demo.EXPORTER) != demo.FIXED_BLOB:
        raise ValueError("original exporter identity changed")
    prepare(root)
    before = (root / demo.EXPORTER).read_bytes()
    subprocess.run(["git", "-C", str(root), "apply", "--check", str(HERE / "epoch_precision.patch")], check=True)
    subprocess.run(["git", "-C", str(root), "apply", str(HERE / "epoch_precision.patch")], check=True)
    after = (root / demo.EXPORTER).read_bytes()
    demo.commit(root, "Propose nanosecond Parquet epoch contract and finite witnesses")
    checker = out / "precision-witness"
    checker.write_text("#!" + sys.executable + "\n" + (HERE / "precision_witness.py").read_text())
    checker.chmod(0o755)
    state = out / "adoption"
    hook.adopt(root, state, checker, 1000)
    server = make_server(out / "assurance.sqlite", secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    credentials = server.store.create_project("nyx-precision", "Proposed Nyx Parquet precision contract", "nyx-space/nyx")
    origin = f"http://127.0.0.1:{server.server_port}"
    endpoint = "/api/v1/projects/nyx-precision"
    head = previous = None
    stages = []

    def publish(label, expected):
        nonlocal head, previous
        data = collect(state, previous=previous,
            purpose="Retain selected epoch instants through Parquet serialization; proposed stronger export contract.",
            conditions=["Finite sample evidence on pinned Nyx with recorded nonpremium build shim; no universal proof."],
            unresolved=["Nyx owner acceptance of nine-digit serialization and downstream compatibility.",
                        "Mission precision tolerance and representative workload adequacy are UNASSESSED."])
        event = request(origin, endpoint + "/branches/main/events", credentials["write_token"],
            {"parent": head, "kind": "observation", "reason": label, "reviewed": True, **data})
        head, previous = event["id"], data["contract"]
        current = request(origin, endpoint + "/branches/main", credentials["read_token"])
        claims = {k: v["status"] for k, v in current["claims"].items()}
        if claims != expected:
            raise AssertionError((label, claims, expected))
        stages.append({"label": label, "event": head, "commit": demo.git(root, "rev-parse", "HEAD"),
            "status": current["status"], "outcome_status": current["outcome_status"], "claims": claims})

    try:
        passing = dict.fromkeys(GROUPS, "PASS")
        publish("Proposed precision contract: repair", passing)
        (root / demo.EXPORTER).write_bytes(before)
        demo.commit(root, "Replay original six-digit exporter under unchanged proposed contract")
        publish("Original exporter replay", {**passing, "ordinary": "FAIL", "ric": "FAIL", "roundtrip": "FAIL"})
        (root / demo.EXPORTER).write_bytes(after)
        demo.commit(root, "Restore qualified nanosecond exporter")
        publish("Repair restored", passing)
        history = request(origin, endpoint + "/branches/main/history", credentials["read_token"])
        bundle = {"schema": 1, "events": history["events"]}
        integrity = verify_export(bundle, head)
        if integrity["events"] != 3:
            raise AssertionError(integrity)
        (out / "history.json").write_text(json.dumps(bundle, indent=2) + "\n")
        command = ["cargo", "run", "--locked", "--quiet", "--manifest-path", str(root / ".mathgraph/native/Cargo.toml"), "--bin", "epoch_precision"]
        probe = subprocess.run(command, cwd=out, capture_output=True, text=True, timeout=900)
        (out / "epoch-precision.tsv").write_text(probe.stdout)
        (out / "epoch-precision.stderr").write_text(probe.stderr)
        rows = list(csv.DictReader(probe.stdout.splitlines(), delimiter="\t"))
        if probe.returncode or [int(r["input_fraction_ns"]) for r in rows] != [0, 1, 789, 999, 1000, 1001, 123456789, 999999999] or any(int(r["delta_ns"]) != 0 for r in rows):
            raise AssertionError("repaired epoch probe incomplete or nonzero")
        logs = [json.loads(p.read_text()) for p in (out / "native-logs").glob("*.json")]
        if len(logs) != 20 or any(classify(r["returncode"], r["stdout"], r["case"]) != r["status"] for r in logs):
            raise AssertionError("native execution roster/classification differs")
        revisions = {s["commit"] for s in stages}
        if {r["source_commit"] for r in logs} != revisions:
            raise AssertionError("native source identities missing")
        lock = root / ".mathgraph/native/Cargo.lock"
        lock_digest = hashlib.sha256(lock.read_bytes()).hexdigest()
        if {r["inputs_sha256"][".mathgraph/native/Cargo.lock"] for r in logs} != {lock_digest}:
            raise AssertionError("consumer lock changed between executions")
        shutil.copyfile(lock, out / "consumer-Cargo.lock")
        demo.git(root, "bundle", "create", str(out / "consumer.bundle"), "HEAD", "^" + demo.FIXED)
        demo.git(root, "bundle", "verify", str(out / "consumer.bundle"))
        report = {"status": "WARRANTED_BOUNDED", "upstream": demo.FIXED, "original": original_result,
            "stages": stages, "history_integrity": integrity, "native_executions": len(logs),
            "precision_observations": len(rows), "consumer_lock_sha256": lock_digest,
            "repair_patch_sha256": hashlib.sha256((HERE / "epoch_precision.patch").read_bytes()).hexdigest(),
            "boundary": "Selected serialization cases only; no mission tolerance, all-input theorem, or owner-approved compatibility promise."}
        (out / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
        return report
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--original-evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.out, args.original_evidence), indent=2))
