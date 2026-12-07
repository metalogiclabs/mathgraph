"""Replay Nyx #615 through the actual assurance service, with fresh native tests.

Requires a disposable checkout at FIXED, cargo, and an installed MathGraph.
All generated evidence and SQLite state remain outside that checkout.
"""
import argparse
import hashlib
import json
import secrets
import subprocess
import sys
import threading
from pathlib import Path

from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server
from mathgraph_check.assurance_store import Store, verify_export

FIXED = "7d3253506471a7b9ff58e87fbee50e4a025e0b3f"
OLD = "09ab47dd4233ad3b80efc64479bf5339739b5570"
EXPORTER = "nyx-core/src/md/trajectory/traj.rs"
TEST = "nyx-core/tests/parquet_frame_fidelity.rs"
TEST_BLOB = "639a814c4d75365ee9ec0a118f7a8f092cd40e57"
FIXED_BLOB = "e80a17db6babf8691343786fe7aa3353b7446302"
COMPAT = "nyx-core/src/dynamics/sequence/config.rs"
CLAIMS = {
    "homogeneous": "The two homogeneous sample states retain frames and coordinates on Parquet round trip.",
    "mixed": "The mixed-frame sample retains frame identity on round trip or is explicitly rejected.",
    "filtered": "Exporting only the second sample state uses its frame, not the excluded first state's frame.",
}
TEST_NAMES = {
    "homogeneous": "uniform_frame_round_trip_preserves_frames_and_coordinates",
    "mixed": "mixed_frames_must_be_preserved_or_explicitly_rejected",
    "filtered": "filtered_export_uses_the_frame_of_the_selected_rows",
}
STRICT_POLICY_TEST = '''
#[rstest]
fn mixed_frames_must_be_explicitly_rejected(mixed_trajectory: Traj<Spacecraft>) {
    let error = round_trip(&mixed_trajectory, "strict-policy")
        .expect_err("reviewed policy requires rejecting the mixed-frame selection");
    assert!(error.contains("Cannot export mixed-frame trajectory to Parquet"));
}
'''


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE).decode().strip()


def commit(root, message):
    git(root, "add", "-f", ".mathgraph", EXPORTER, COMPAT, TEST, "Cargo.lock")
    git(root, "-c", "user.name=MathGraph Nyx demo", "-c", "user.email=demo@example.invalid",
        "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def instrument(root, output):
    if git(root, "rev-parse", "HEAD") != FIXED or git(root, "status", "--porcelain"):
        raise ValueError("use a clean disposable Nyx checkout at " + FIXED)
    if git(root, "hash-object", TEST) != TEST_BLOB or git(root, "hash-object", EXPORTER) != FIXED_BLOB:
        raise ValueError("upstream regression or exporter blob differs from the pinned source")
    source = (root / COMPAT).read_text()
    replacements = [
        ("use crate::dynamics::{SolidTides, SpacecraftDynamics};",
         'use crate::dynamics::SpacecraftDynamics;\n#[cfg(feature = "premium")]\nuse crate::dynamics::SolidTides;'),
        ("        if let Some(solid_tides) = &self.accel_models.solid_tides {",
         '        #[cfg(feature = "premium")]\n        if let Some(solid_tides) = &self.accel_models.solid_tides {'),
        ("    pub solid_tides: Option<SolidTides>,",
         '    #[cfg(feature = "premium")]\n    pub solid_tides: Option<SolidTides>,'),
        ('        fields.insert(\n            "solid_tides".to_string(),',
         '        #[cfg(feature = "premium")]\n        fields.insert(\n            "solid_tides".to_string(),'),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError("nonpremium compatibility shim no longer matches exactly")
        source = source.replace(old, new, 1)
    (root / COMPAT).write_text(source)
    (output / "nonpremium-build-shim.patch").write_text(git(root, "diff", "--", COMPAT) + "\n")
    subprocess.run(["cargo", "generate-lockfile", "--manifest-path", str(root / "Cargo.toml")], check=True)
    (output / "Cargo.lock").write_bytes((root / "Cargo.lock").read_bytes())
    for tool in ("cargo", "rustc"):
        (output / (tool + ".txt")).write_text(subprocess.check_output([tool, "--version"], text=True))
    control = root / ".mathgraph"
    control.mkdir()
    (control / "nyx-policy.json").write_text(json.dumps({"mixed": "preserve-or-reject"}) + "\n")
    (control / "nyx-cases").mkdir()
    for cid, name in TEST_NAMES.items():
        (control / "nyx-cases" / (cid + ".json")).write_text(json.dumps({"test": name}) + "\n")
    paths = ["nyx-core/src/", "nyx-core/Cargo.toml", "nyx-py/Cargo.toml", "Cargo.toml",
             "Cargo.lock", TEST, ".mathgraph/nyx-policy.json"]
    declaration = {"version": 1, "claims": dict(CLAIMS), "routes": [
        {"conclusion": cid, "inputs": paths + [f".mathgraph/nyx-cases/{cid}.json"]} for cid in CLAIMS]}
    (control / "claim-dependencies.json").write_text(json.dumps(declaration, indent=2) + "\n")
    original = (root / TEST).read_bytes()
    return declaration, original


def review_browser(server, credentials, output, before, after):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 950})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        page.locator("#project").fill("nyx-frames")
        page.locator("#token").fill(credentials["read_token"])
        page.locator("#load").click()
        expect(page.locator("#verdict")).to_contain_text("PASS")
        require(page.locator("#claims .PASS").count() == 3, "browser must show three passing claims")
        require(page.locator("#timeline article").count() == 6, "browser must retain six events")
        page.locator("#before").select_option(before)
        page.locator("#after").select_option(after)
        page.locator("#compare").click()
        expect(page.locator("#difference")).to_contain_text("PASS → FAIL")
        expect(page.locator("#difference")).to_contain_text("1 claims retain")
        page.locator("#revision").fill("f" * 40)
        page.locator("#load").click()
        expect(page.locator("#verdict")).to_contain_text("UNKNOWN")
        require(page.locator("#claims .UNKNOWN").count() == 3, "unmeasured revision must show UNKNOWN")
        page.locator("#revision").fill("")
        page.locator("#load").click()
        expect(page.locator("#verdict")).to_contain_text("PASS")
        page.locator("#token").fill("")
        require(not errors, "browser reported a page error")
        page.screenshot(path=str(output / "nyx-assurance-review.png"), full_page=True)
        browser.close()


def run(root, output, browser=False):
    root, output = root.resolve(), output.resolve()
    if output.is_relative_to(root):
        raise ValueError("evidence and state must be outside the Nyx checkout")
    output.mkdir(parents=True, exist_ok=False)
    declaration, original_tests = instrument(root, output)
    fixed_exporter = (root / EXPORTER).read_bytes()
    checker = output / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" + Path(__file__).with_name("nyx_native_witness.py").read_text())
    checker.chmod(0o755)
    state = output / "adoption"
    baseline_commit = commit(root, "Instrument pinned Nyx repair for assurance replay")
    hook.adopt(root, state, checker, 1600)
    server = make_server(output / "assurance.sqlite", secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    credentials = server.store.create_project("nyx-frames", "Nyx Parquet frame preservation", "nyx-space/nyx")
    origin = f"http://127.0.0.1:{server.server_port}"
    endpoint = "/api/v1/projects/nyx-frames"
    head, previous = None, None
    milestones = {}

    def publish(key, reviewed=False):
        nonlocal head, previous
        data = collect(state, previous=previous,
                       purpose="Preserve reference-frame meaning across selected trajectory rows and Parquet metadata.",
                       conditions=["Three upstream sample regressions; nonpremium compatibility shim; dependency lock archived.",
                                   "PASS is finite test evidence, not a trajectory-wide or mission-safety proof."],
                       unresolved=["Confirm adequacy for a real downstream mission and representative trajectories."])
        payload = {"parent": head, "kind": "observation", "reason": key, "reviewed": reviewed, **data}
        event = request(origin, endpoint + "/branches/main/events", credentials["write_token"], payload)
        result = {"event": event["id"], "contract_changed": event["contract_changed"],
                  "current": request(origin, endpoint + "/branches/main", credentials["read_token"])}
        head, previous = result["event"], data["contract"]
        milestones[key] = {"head": head, "commit": data["source"]["commit"],
                           "dirty": data["source"]["dirty"], "status": result["current"]["status"],
                           "claims": {cid: row["status"] for cid, row in result["current"]["claims"].items()}}
        return result

    try:
        first = publish("Repaired upstream baseline", reviewed=True)
        require(first["current"]["status"] == "PASS", 'baseline must pass')
        old_exporter = subprocess.check_output(["git", "-C", str(root), "show", OLD + ":" + EXPORTER])
        (root / EXPORTER).write_bytes(old_exporter)
        commit(root, "Replay only the historical exporter; retain identical native tests and lock")
        failed = publish("Historical exporter regression")
        require(milestones["Historical exporter regression"]["claims"] == {
            "homogeneous": "PASS", "mixed": "FAIL", "filtered": "FAIL"}, "historical regression verdicts differ")
        (root / EXPORTER).write_bytes(fixed_exporter)
        commit(root, "Restore exact upstream exporter repair")
        restored = publish("Upstream repair restored")
        require(restored["current"]["status"] == "PASS", 'restored exporter must pass')
        # Tightening the requirement adds a separating witness; it is not an
        # inference that the old preserve-or-reject requirement meant reject.
        declaration["claims"]["mixed"] = "The mixed-frame sample must be explicitly rejected."
        (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(declaration, indent=2) + "\n")
        (root / ".mathgraph/nyx-policy.json").write_text(json.dumps({"mixed": "reject"}) + "\n")
        (root / ".mathgraph/nyx-cases/mixed.json").write_text(
            json.dumps({"test": "mixed_frames_must_be_explicitly_rejected"}) + "\n")
        (root / TEST).write_bytes(original_tests + STRICT_POLICY_TEST.encode())
        commit(root, "Propose stricter mixed-frame rejection policy with an additional native witness")
        hook.adopt(root, state, checker, 1600)
        try:
            publish("Unreviewed stricter requirement")
        except ValueError as error:
            if "review" not in str(error).lower():
                raise
            (output / "rejected-requirement.txt").write_text(str(error) + "\n")
        else:
            raise AssertionError("unreviewed requirement change was admitted")
        adopted = publish("Reviewed mixed-frame rejection policy", reviewed=True)
        require(adopted["contract_changed"] and adopted["current"]["status"] == "PASS", 'reviewed policy must change the contract and pass')
        withdrawal = request(origin, endpoint + "/branches/main/events", credentials["write_token"],
                             {"parent": head, "kind": "withdrawal", "reason": "Withdraw selected-row witness evidence",
                              "paths": [".mathgraph/nyx-cases/filtered.json"]})
        head = withdrawal["id"]
        withdrawn = request(origin, endpoint + "/branches/main", credentials["read_token"])
        require({cid: row["status"] for cid, row in withdrawn["claims"].items()} == {
            "filtered": "UNKNOWN", "mixed": "PASS", "homogeneous": "PASS"}, "withdrawal must be selective")
        milestones["Filtered evidence withdrawn"] = {"head": head, "commit": withdrawal["source"]["commit"],
            "dirty": withdrawal["source"]["dirty"], "status": withdrawn["status"],
            "claims": {cid: row["status"] for cid, row in withdrawn["claims"].items()}}
        (output / "withdrawal.json").write_text(json.dumps(withdrawn, indent=2) + "\n")
        fresh = publish("Fresh native evidence restored")
        require(fresh["current"]["status"] == "PASS", "fresh replay must restore support")
        unmeasured = request(origin, endpoint + "/branches/main?revision=" + "f" * 40, credentials["read_token"])
        require(unmeasured["status"] == "UNKNOWN" and all(
            row["status"] == "UNKNOWN" for row in unmeasured["claims"].values()), "unmeasured revision must stay UNKNOWN")
        (output / "unmeasured-revision.json").write_text(json.dumps(unmeasured, indent=2) + "\n")
        native_logs = [json.loads(path.read_text()) for path in (output / "native-logs").glob("*.json")]
        require(len(native_logs) == 24, 'expected 24 native executions')
        require({row["source_commit"] for row in native_logs} == {row["commit"] for row in milestones.values()}, 'native logs must cover every measured source revision')
        lock_sha256 = hashlib.sha256((output / "Cargo.lock").read_bytes()).hexdigest()
        require({row["inputs_sha256"]["Cargo.lock"] for row in native_logs} == {lock_sha256}, 'dependency lock must stay fixed')
        history = request(origin, endpoint + "/branches/main/history", credentials["read_token"])
        bundle = {"schema": 1, "events": history["events"]}
        (output / "history.json").write_text(json.dumps(bundle, indent=2) + "\n")
        integrity = verify_export(bundle, head)
        require(integrity["events"] == 6, 'expected six retained assurance events')
        difference = request(origin, endpoint + "/compare?before=" + first["event"] + "&after=" + failed["event"],
                             credentials["read_token"])
        (output / "regression-diff.json").write_text(json.dumps(difference, indent=2) + "\n")
        server.store.backup(output / "backup.sqlite")
        require(Store(output / "backup.sqlite").current("nyx-frames", "main")["head"] == head, 'backup must retain the final head')
        # Keep the four instrumented source commits resolvable after the CI
        # checkout disappears. The small bundle requires the pinned Nyx parent.
        bundle_path = output / "consumer.bundle"
        git(root, "bundle", "create", str(bundle_path), "HEAD", "^" + FIXED)
        git(root, "bundle", "verify", str(bundle_path))
        if browser:
            review_browser(server, credentials, output, first["event"], failed["event"])
        # Credentials stay private; exported hash-linked history contains none.
        private = output / "local-credentials.json"
        private.write_text(json.dumps(credentials) + "\n")
        private.chmod(0o600)
        report = {"status": "WARRANTED_BOUNDED", "upstream": {"repaired_revision": FIXED,
                  "historical_exporter_revision": OLD, "test_blob": TEST_BLOB, "fixed_exporter_blob": FIXED_BLOB},
                  "instrumented_baseline_commit": baseline_commit, "milestones": milestones,
                  "unreviewed_requirement": "REJECTED", "unmeasured_revision": "UNKNOWN", "history": integrity,
                  "native_executions": len(native_logs), "cargo_lock_sha256": lock_sha256,
                  "consumer_bundle_sha256": hashlib.sha256(bundle_path.read_bytes()).hexdigest(),
                  "browser": "PASS" if browser else "NOT_RUN",
                  "boundary": "Fresh native sample tests and authenticated producer observations through the real HTTP service. Synthetic instrumented Git commits; nonpremium build shim. No independent customer, universal frame theorem or mission-safety claim."}
        (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
        return report
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="disposable Nyx checkout at the pinned repaired revision")
    parser.add_argument("--output", type=Path, required=True, help="new evidence directory outside that checkout")
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    run(args.root, args.output, args.browser)
