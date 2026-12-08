"""Measure declared coverage on our Nyx fork using explicitly seeded changes.

This is a sensitivity experiment, not a claim to find every repository defect.
Native holdout results are retained even when the initially adopted cases PASS.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import secrets
import subprocess
import sys
import threading

from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server
from mathgraph_check.assurance_store import verify_export

spec = importlib.util.spec_from_file_location("canonical_nyx_demo", Path(__file__).with_name("nyx_assurance_demo.py"))
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
HOLDOUT_NAME = "nonzero_x_velocity_round_trip_preserves_coordinates"
HOLDOUT = '''
#[test]
fn nonzero_x_velocity_round_trip_preserves_coordinates() {
    let mut source = trajectory(EARTH_J2000);
    source.states[0].orbit.velocity_km_s.x = 1.25;
    source.states[1].orbit.velocity_km_s.x = -2.5;
    let recovered = round_trip(&source, "nonzero-vx-holdout").expect("holdout round trip");
    assert_eq!(recovered.states.len(), source.states.len());
    for (before, after) in source.states.iter().zip(recovered.states.iter()) {
        assert_eq!(before.orbit.frame, after.orbit.frame);
        assert_eq!(before.orbit.radius_km, after.orbit.radius_km);
        assert_eq!(before.orbit.velocity_km_s, after.orbit.velocity_km_s);
    }
}
'''


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mutants(accepted, historical):
    guard = "        if let Some(state) = states.iter().find(|state| state.frame() != frame) {"
    start = accepted.index(guard)
    end = accepted.index("        let more_meta =", start)
    slot = "Ok(value) => data.append_value(value),"
    require(accepted.count(slot) == 1, "numeric export mutation no longer matches uniquely")
    def scaled(component):
        return accepted.replace(slot, "Ok(value) => data.append_value(value * if field == StateParameter::Element("
            + "anise::analysis::prelude::OrbitalElement::" + component + ") { 2.0 } else { 1.0 }),")
    return {"historical-exporter": historical,
            "missing-mixed-frame-refusal": accepted[:start] + accepted[end:],
            "seeded-vy-times-two": scaled("VY"), "seeded-vx-times-two": scaled("VX")}


def run(root, output, discover_affine=False):
    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root), "evidence must remain outside Nyx")
    output.mkdir(parents=True, exist_ok=False)
    declaration, original_tests = demo.instrument(root, output)
    affine = None
    if discover_affine:
        import nyx_affine_adequacy as adequacy
        p = adequacy.plan(original_tests.decode())
        affine = {"status": "CANDIDATE", "plan": p, "measurements": {}, "native_calls": 0}
        (output / "qualification.json").write_text(json.dumps({"status": "INCOMPLETE", "affine": affine}, indent=2))
    exporter = root / demo.EXPORTER
    accepted = exporter.read_text()
    historical = subprocess.check_output(["git", "-C", str(root), "show", demo.OLD + ":" + demo.EXPORTER], text=True)
    changes = mutants(accepted, historical)
    (root / demo.TEST).write_bytes(original_tests + (adequacy.render(p).encode() if affine else b"") + HOLDOUT.encode())
    (root / ".mathgraph/nyx-cases/holdout.json").write_text(json.dumps({"test": HOLDOUT_NAME}) + "\n")
    # Compile the exact upstream integration-test file as a small consumer crate.
    # This avoids unrelated Nyx dev-dependencies and platform linker settings.
    native = root / ".mathgraph/native"
    native.mkdir()
    (native / "Cargo.toml").write_text('''[package]
name = "mathgraph-nyx-coverage"
version = "0.1.0"
edition = "2024"
license = "AGPL-3.0-or-later"
[workspace]
[dependencies]
nyx-space = { path = "../../nyx-core", default-features = false }
anise = { version = "0.10.6", features = ["analysis"] }
rstest = "0.26.1"
[[test]]
name = "parquet_frame_fidelity"
path = "../../nyx-core/tests/parquet_frame_fidelity.rs"
[profile.dev]
debug = 0
incremental = false
[profile.test]
debug = 0
incremental = false
''')
    subprocess.run(["cargo", "generate-lockfile", "--manifest-path", str(native / "Cargo.toml")], cwd=output, check=True)
    (output / "Cargo.lock").write_bytes((native / "Cargo.lock").read_bytes())
    for route in declaration["routes"]:
        route["inputs"].insert(-1, ".mathgraph/native/")
    (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(declaration, indent=2) + "\n")
    script = Path(__file__).with_name("nyx_native_witness.py").read_text()
    script = script.replace('TESTS = {', 'TESTS = {\n    "holdout": "' + HOLDOUT_NAME + '",', 1)
    script = script.replace('["cargo", "test", "--locked", "--no-default-features", "--package", "nyx-space",',
        '["cargo", "test", "--locked", "--manifest-path", str(Path.cwd() / ".mathgraph/native/Cargo.toml"),')
    script = script.replace('subprocess.run(command, capture_output=True',
        'subprocess.run(command, cwd=Path(__file__).resolve().parent, capture_output=True')
    script = script.replace('"Cargo.lock", case_path', '".mathgraph/native/Cargo.lock", case_path')
    checker = output / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" + script)
    checker.chmod(0o755)
    state = output / "adoption-private"
    revisions = []
    baseline = demo.commit(root, "Adopt three original Nyx cases; retain an undeclared native holdout")
    revisions.append(baseline)
    hook.adopt(root, state, checker, 1600)
    server = make_server(output / "assurance-private.sqlite", secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    credentials = server.store.create_project("nyx-fork-coverage", "Nyx fork coverage challenge", "metalogiclabs/nyx")
    origin = f"http://127.0.0.1:{server.server_port}"
    endpoint = "/api/v1/projects/nyx-fork-coverage"
    head, previous = None, None
    matrices = {"original": {}, "expanded": {}}
    events = {}

    def publish(label, reviewed=False):
        nonlocal head, previous
        data = collect(state, previous=previous, purpose="Preserve frame and coordinate meaning for the explicitly declared finite trajectory cases.",
            conditions=["Own fork fix/614-parquet-frame-fidelity at " + demo.FIXED,
                        "Seeded exporter mutations, unchanged holdout input values, locked dependencies and recorded nonpremium shim."],
            unresolved=["Repository-wide completeness, every possible trajectory and mission adequacy are not established."])
        event = request(origin, endpoint + "/branches/main/events", credentials["write_token"],
                        {"parent": head, "kind": "observation", "reason": label, "reviewed": reviewed, **data})
        current = request(origin, endpoint + "/branches/main", credentials["read_token"])
        head, previous = event["id"], data["contract"]
        events[label] = {"head": head, "commit": data["source"]["commit"], "status": current["status"],
                         "claims": {k: v["status"] for k, v in current["claims"].items()},
                         "outcome_status": current["outcome_status"]}
        print(json.dumps({"stage": label, **events[label]}), flush=True)
        return current

    def source(label, code):
        exporter.write_text(code)
        revisions.append(demo.commit(root, label))

    def holdout():
        result = subprocess.run([str(checker), "holdout"], cwd=root, capture_output=True, text=True)
        return {"status": {0: "PASS", 1: "FAIL"}.get(result.returncode, "UNKNOWN"),
                "observation": json.loads(result.stdout) if result.returncode in (0, 1) else None,
                "error": result.stderr if result.returncode not in (0, 1) else ""}

    def measure_affine(label):
        if affine is not None:
            affine["measurements"][label] = adequacy.measure(root, output, demo, p)
            affine["native_calls"] += 1
            (output / "qualification.json").write_text(json.dumps({"status": "INCOMPLETE", "affine": affine}, indent=2))

    try:
        first = publish("original-baseline", reviewed=True)
        require(first["status"] == "PASS", "initial native baseline must pass")
        measure_affine("baseline")
        for label, code in changes.items():
            source("SEEDED original coverage: " + label, code)
            current = publish("original:" + label)
            measure_affine(label)
            matrices["original"][label] = {"declared_status": current["status"],
                                            "claims": events["original:" + label]["claims"], "holdout": holdout()}
        require(matrices["original"]["seeded-vx-times-two"]["declared_status"] == "PASS", "expected zero-VX coverage gap was not reproduced")
        require(matrices["original"]["seeded-vx-times-two"]["holdout"]["status"] == "FAIL", "independent holdout did not expose the gap")
        source("Restore repaired exporter before expanding declared coverage", accepted)
        declaration["claims"]["holdout"] = "The two additional sample states retain nonzero positive and negative X velocity on Parquet round trip."
        declaration["routes"].append({"conclusion": "holdout", "inputs": [*declaration["routes"][0]["inputs"][:-1], ".mathgraph/nyx-cases/holdout.json"]})
        (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(declaration, indent=2) + "\n")
        revisions.append(demo.commit(root, "Propose explicit coverage expansion to nonzero-VX holdout"))
        hook.adopt(root, state, checker, 1600)
        try:
            publish("unreviewed-coverage-expansion")
        except ValueError as error:
            require("review" in str(error).lower(), "coverage expansion failed for an unexpected reason")
            (output / "rejected-expansion.txt").write_text(str(error) + "\n")
        else:
            raise ValueError("coverage expansion bypassed explicit adoption")
        publish("expanded-baseline", reviewed=True)
        for label, code in changes.items():
            source("SEEDED expanded coverage: " + label, code)
            current = publish("expanded:" + label)
            matrices["expanded"][label] = {"declared_status": current["status"], "claims": events["expanded:" + label]["claims"]}
        source("Harmless documentation control with repaired exporter", accepted)
        readme = root / "README.md"
        readme.write_text(readme.read_text() + "\n<!-- Local assurance coverage control. -->\n")
        demo.git(root, "add", "README.md")
        revisions.append(demo.commit(root, "Harmless documentation-only control"))
        harmless = publish("harmless-documentation")
        measure_affine("harmless")
        source("SEEDED build-error control; no behavior verdict is warranted", accepted + "\nthis is intentionally invalid Rust\n")
        unknown = publish("native-build-error")
        measure_affine("build-error")
        source("Restore exact repaired exporter after the bounded challenge", accepted)
        final = publish("final-restoration")
        measure_affine("restored")
        original_detected = sum(row["declared_status"] == "FAIL" for row in matrices["original"].values())
        expanded_detected = sum(row["declared_status"] == "FAIL" for row in matrices["expanded"].values())
        require(original_detected == 3 and expanded_detected == 4, "unexpected mutation sensitivity")
        require(harmless["status"] == "PASS" and unknown["status"] == "UNKNOWN" and final["status"] == "PASS", "control classification failed")
        require(final["outcome_status"] == "UNRESOLVED", "sample PASS must not resolve repository adequacy")
        history = request(origin, endpoint + "/branches/main/history", credentials["read_token"])
        bundle = {"schema": 1, "events": history["events"]}
        (output / "history.json").write_text(json.dumps(bundle, indent=2) + "\n")
        integrity = verify_export(bundle, head)
        for i, sha in enumerate(revisions):
            demo.git(root, "update-ref", f"refs/mathgraph/challenge-{i}", sha)
        demo.git(root, "bundle", "create", str(output / "consumer.bundle"), "HEAD", *[f"refs/mathgraph/challenge-{i}" for i in range(len(revisions))], "^" + demo.FIXED)
        report = {"status": "WARRANTED_BOUNDED", "fork": "https://github.com/metalogiclabs/nyx", "fork_revision": demo.FIXED,
            "seeded_behavior_changes": len(changes), "original_detected": original_detected, "expanded_detected": expanded_detected,
            "matrix": matrices, "harmless_control": harmless["status"], "build_error_control": unknown["status"],
            "final_status": final["status"], "repository_adequacy": final["outcome_status"], "history": integrity,
            "events": events, "boundary": "Known and explicitly seeded changes on an instrumented own fork. The zero-VX holdout was deliberately chosen after inspecting fixture values, not blinded. Finite sensitivity and control classification only; not every bug or trajectory."}
        if affine is not None:
            m = affine["measurements"]
            union = sum(m[label]["status"] == "FAIL" or matrices["original"][label]["declared_status"] == "FAIL" for label in changes)
            affine["union_detected"] = union
            affine["candidate_gate"] = (p["rank_after"] == p["dimension"] and
                all(m[k]["status"] == "PASS" for k in ("baseline", "harmless", "restored")) and
                all(m[k]["status"] == "FAIL" for k in ("seeded-vx-times-two", "seeded-vy-times-two")) and
                all(m[k]["status"] != "UNKNOWN" for k in changes) and
                m["build-error"]["status"] == "UNKNOWN" and union == 4 and affine["native_calls"] == 8)
            affine["status"] = "DEVELOPMENT_NATIVE_PASS" if affine["candidate_gate"] else "NOT_QUALIFIED"
            affine["boundary"] = "Exposed development panel; supplied Cartesian adapter and affine completion grammar. Conventional equal-information basis generation ties by construction. No automatic adoption, novel G2/G3 or general coverage claim."
            report["affine"] = affine
        (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
        if affine is not None:
            require(affine["candidate_gate"], "affine development gate not qualified")
        return report
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.output, discover_affine=True), indent=2))
