"""Classifier negatives; native execution is qualified separately in CI."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location(
    "nyx_native_witness", Path(__file__).parents[1] / "examples/nyx_native_witness.py")
witness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(witness)
NAME = witness.TESTS["mixed"]
PASS = f"running 1 test\ntest {NAME} ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 2 filtered out; finished in 0.01s\n"
FAIL = f"running 1 test\ntest {NAME} ... FAILED\n\ntest result: FAILED. 0 passed; 1 failed; 0 ignored; 2 filtered out; finished in 0.01s\n"


@pytest.mark.parametrize("code,stdout,expected", [
    (0, PASS, "PASS"),
    (101, FAIL, "FAIL"),
    (101, "error[E0432]: unresolved import", "UNKNOWN"),
    (0, "test result: ok. 0 passed; 0 failed; 3 filtered out;", "UNKNOWN"),
    (101, PASS, "UNKNOWN"),
    (0, FAIL, "UNKNOWN"),
    (124, "", "UNKNOWN"),
    (0, PASS.replace(NAME, NAME + "_other"), "UNKNOWN"),
    (0, PASS + PASS, "UNKNOWN"),
    (101, FAIL.replace("0 passed; 1 failed;", "1 passed; 1 failed;"), "UNKNOWN"),
])
def test_native_result_requires_one_exact_executed_test(code, stdout, expected):
    assert witness.classify(NAME, code, stdout) == expected


def test_source_receipt_has_no_claim_from_unselected_test():
    assert witness.classify(witness.TESTS["filtered"], 0, PASS) == "UNKNOWN"


@pytest.mark.parametrize("shallow", [False, True])
def test_lifecycle_orchestration_with_explicitly_simulated_cargo(tmp_path, monkeypatch, shallow):
    """Exercise real Git, adoption, HTTP and export; this is not a Rust result."""
    spec = importlib.util.spec_from_file_location(
        "nyx_demo", Path(__file__).parents[1] / "examples/nyx_assurance_demo.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    root, binaries = tmp_path / "source", tmp_path / "bin"
    root.mkdir()
    binaries.mkdir()
    files = {demo.EXPORTER: "old exporter", demo.TEST: "// simulated test fixture\n",
             demo.COMPAT: 'use crate::dynamics::{SolidTides, SpacecraftDynamics};\n'
             '        if let Some(solid_tides) = &self.accel_models.solid_tides {\n'
             '    pub solid_tides: Option<SolidTides>,\n'
             '        fields.insert(\n            "solid_tides".to_string(),\n',
             "Cargo.toml": "fixture", "nyx-core/Cargo.toml": "fixture", "nyx-py/Cargo.toml": "fixture"}
    for path, content in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
    git("init", "-q")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    git("add", ".")
    git("commit", "-qm", "simulated old exporter")
    monkeypatch.setattr(demo, "OLD", git("rev-parse", "HEAD"))
    (root / demo.EXPORTER).write_text("fixed exporter")
    git("add", ".")
    git("commit", "-qm", "simulated fixed exporter")
    monkeypatch.setattr(demo, "FIXED", git("rev-parse", "HEAD"))
    monkeypatch.setattr(demo, "FIXED_BLOB", git("hash-object", demo.EXPORTER))
    monkeypatch.setattr(demo, "TEST_BLOB", git("hash-object", demo.TEST))
    from mathgraph_check import nyx_native
    for name in ("FIXED", "FIXED_BLOB", "TEST_BLOB"):
        monkeypatch.setattr(nyx_native, name, getattr(demo, name))
    upstream = root
    if shallow:
        # Match Actions: two individually fetched shallow source revisions.
        root = tmp_path / "shallow-source"
        subprocess.run(["git", "clone", "-q", "--no-local", "--depth=1", str(upstream), str(root)], check=True)
        git("fetch", "-q", "--depth=1", "origin", demo.OLD)
    fake_cargo = '''#!/usr/bin/env python3
import pathlib,sys
if sys.argv[1]=='--version': print('SIMULATED TOOLCHAIN'); sys.exit(0)
if sys.argv[1]=='generate-lockfile':
 pathlib.Path(sys.argv[sys.argv.index('--manifest-path')+1]).with_name('Cargo.lock').write_text('simulated dependency lock')
 sys.exit(0)
name=sys.argv[sys.argv.index('parquet_frame_fidelity')+1]
bad=pathlib.Path('nyx-core/src/md/trajectory/traj.rs').read_text().startswith('old') and not name.startswith('uniform')
print('running 1 test')
print('test '+name+' ... '+('FAILED' if bad else 'ok'))
print('test result: '+('FAILED. 0 passed; 1 failed;' if bad else 'ok. 1 passed; 0 failed;')+' 2 filtered out;')
sys.exit(101 if bad else 0)
'''
    for name in ("cargo", "rustc"):
        path = binaries / name
        path.write_text(fake_cargo)
        path.chmod(0o755)
    import os
    monkeypatch.setenv("PATH", str(binaries) + os.pathsep + os.environ["PATH"])
    output = tmp_path / "evidence"
    report = demo.run(root, output)
    assert report["history"]["events"] == 6
    assert report["milestones"]["Historical exporter regression"]["claims"] == {
        "filtered": "FAIL", "mixed": "FAIL", "homogeneous": "PASS"}
    assert all(not row["dirty"] for row in report["milestones"].values())
    assert len(json.loads((output / "history.json").read_text())["events"]) == 6
    assert report["milestones"]["Filtered evidence withdrawn"]["claims"] == {
        "filtered": "UNKNOWN", "mixed": "PASS", "homogeneous": "PASS"}
    assert report["milestones"]["Fresh native evidence restored"]["status"] == "PASS"
    assert report["unmeasured_revision"] == "UNKNOWN"
    assert {v["status"] for v in json.loads((output / "unmeasured-revision.json").read_text())["claims"].values()} == {"UNKNOWN"}
    assert (output / "rejected-requirement.txt").is_file()
    logs = [json.loads(path.read_text()) for path in (output / "native-logs").glob("*.json")]
    assert len(logs) == 24
    assert {row["source_commit"] for row in logs} == {row["commit"] for row in report["milestones"].values()}
    assert {row["inputs_sha256"]["Cargo.lock"] for row in logs} == {report["cargo_lock_sha256"]}
    # Each measured Git identity survives removal of the producer checkout.
    recovered = tmp_path / "recovered"
    subprocess.run(["git", "init", "-q", str(recovered)], check=True)
    subprocess.run(["git", "-C", str(recovered), "fetch", "-q", str(upstream), demo.FIXED], check=True)
    assert subprocess.run(["git", "-C", str(recovered), "cat-file", "-e",
                           report["instrumented_baseline_commit"] + "^{commit}"],
                          capture_output=True).returncode != 0
    subprocess.run(["git", "-C", str(recovered), "fetch", "-q", str(output / "consumer.bundle"), "HEAD"], check=True)
    for row in report["milestones"].values():
        subprocess.run(["git", "-C", str(recovered), "cat-file", "-e", row["commit"] + "^{commit}"], check=True)
