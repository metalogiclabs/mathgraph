"""Shared preparation for the finite Nyx consumer profiles; no credentials."""
import hashlib
import json
import subprocess
from pathlib import Path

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

