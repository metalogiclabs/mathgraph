"""Exercise proposed export promises with the existing pinned Nyx setup.

Reuses the qualified nonpremium preparation and exact-test classifier. The
contract stays author-proposed; this is not owner approval or a blinded study.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


demo = sibling("nyx_assurance_demo")
witness = sibling("nyx_native_witness")
ORIGINAL = {key: "original::" + name for key, name in demo.TEST_NAMES.items()}
CONTRACT_PATH = Path(__file__).with_name("nyx_export_contract.json")
CONTRACT = json.loads(CONTRACT_PATH.read_text())
NAMES = {**ORIGINAL, **{key: row["test"] for key, row in CONTRACT["claims"].items()}}
FIXTURE = ".mathgraph/config_contract.rs"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replace_once(text, before, after):
    require(text.count(before) == 1, "source patch must match exactly once")
    return text.replace(before, after, 1)


def transform_exporter(source, before, after):
    start = source.index("    pub fn to_parquet<P: AsRef<Path>>(")
    end = source.index("    /// Allows resampling", start)
    return source[:start] + replace_once(source[start:end], before, after) + source[end:]


def seeded_changes(source):
    return {
        "fields": transform_exporter(source, "Some(fields) => fields,", "Some(_) => S::export_params(),"),
        "metadata": transform_exporter(source, "metadata.insert(k, v);", "let _ = (k, v);"),
        "timestamp": transform_exporter(source, "let path_buf = cfg.actual_path(path);", "let path_buf = path.as_ref().to_path_buf();"),
    }


def proposed_sampling_repair(source):
    first = transform_exporter(source,
        "if cfg.start_epoch.is_some() || cfg.end_epoch.is_some() || cfg.step.is_some() {",
        "if cfg.step.is_some() {")
    return transform_exporter(first, "            self.states.to_vec()",
        "            self.states.iter().filter(|state| {\n"
        "                cfg.start_epoch.map_or(true, |epoch| state.epoch() >= epoch)\n"
        "                    && cfg.end_epoch.map_or(true, |epoch| state.epoch() <= epoch)\n"
        "            }).cloned().collect::<Vec<S>>()")


def invoke(root, output, label, claim, name):
    command = ["cargo", "test", "--locked", "--manifest-path", str(root / ".mathgraph/native/Cargo.toml"),
               "--test", "export_contract", name, "--", "--exact", "--nocapture"]
    record = {"stage": label, "claim": claim, "test": name, "command": command,
              "source_commit": demo.git(root, "rev-parse", "HEAD"),
              "inputs_sha256": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in
                  (demo.EXPORTER, demo.TEST, demo.COMPAT, FIXTURE, ".mathgraph/native/Cargo.toml", ".mathgraph/native/Cargo.lock")}}
    try:
        result = subprocess.run(command, cwd=output, capture_output=True, text=True, timeout=1500)
        record.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        record["status"] = witness.classify(name, result.returncode, result.stdout)
    except (OSError, subprocess.SubprocessError) as error:
        record.update(status="UNKNOWN", error=str(error))
    (output / "native-logs" / (label + "-" + claim + ".json")).write_text(json.dumps(record, indent=2) + "\n")
    return record["status"]


def run(root, output):
    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root), "keep generated evidence outside Nyx")
    output.mkdir(parents=True, exist_ok=False)
    (output / "native-logs").mkdir()
    # This existing helper checks clean upstream and blob identities, records
    # the established nonpremium shim, and retains toolchain information.
    demo.instrument(root, output)
    exporter = root / demo.EXPORTER
    original = exporter.read_text()
    changes = seeded_changes(original)
    repair = proposed_sampling_repair(original)
    shutil.copyfile(CONTRACT_PATH, output / "contract.json")
    shutil.copyfile(Path(__file__).with_name("nyx_export_contract.rs"), root / FIXTURE)
    native = root / ".mathgraph/native"
    native.mkdir()
    (native / "Cargo.toml").write_text('''[package]
name = "mathgraph-nyx-export-contract"
version = "0.1.0"
edition = "2024"
license = "AGPL-3.0-or-later"
[workspace]
[dependencies]
nyx-space = { path = "../../nyx-core", default-features = false }
anise = { version = "0.10.6", features = ["analysis"] }
parquet = { version = "59.0.0", default-features = false, features = ["arrow", "zstd"] }
rstest = "0.26.1"
[[test]]
name = "export_contract"
path = "../config_contract.rs"
[profile.dev]
debug = 0
incremental = false
[profile.test]
debug = 0
incremental = false
''')
    subprocess.run(["cargo", "generate-lockfile", "--manifest-path", str(native / "Cargo.toml")], cwd=output, check=True)
    shutil.copyfile(native / "Cargo.lock", output / "Cargo.lock")
    stages, revisions = {}, []

    def observe(label, code):
        exporter.write_text(code)
        revision = demo.commit(root, "Export contract finite experiment: " + label)
        revisions.append(revision)
        require(not demo.git(root, "status", "--porcelain"), "source must be clean before measurement")
        rows = {key: invoke(root, output, label, key, name) for key, name in NAMES.items()}
        require(not demo.git(root, "status", "--porcelain"), "source changed during measurement")
        stages[label] = {"commit": revision, "claims": rows}
        (output / "stages.json").write_text(json.dumps(stages, indent=2) + "\n")
        print(json.dumps({"stage": label, "claims": rows}), flush=True)
        require(all(rows[key] == "PASS" for key in ORIGINAL), "original frame control failed or was inconclusive")
        require("UNKNOWN" not in rows.values(), "native result is inconclusive; retain logs")
        return rows

    baseline = observe("baseline", original)
    for key in changes:
        require(baseline[key] == "PASS", "seeded fault needs a passing target-claim baseline")
    for key, code in changes.items():
        rows = observe("seeded-" + key, code)
        require(rows[key] == "FAIL", "targeted seeded fault was not detected")
        require(all(rows[k] == baseline[k] for k in NAMES if k != key), "seed changed an unrelated observed claim")
    restored = observe("restored", original)
    require(restored == baseline, "restored source did not reproduce baseline")
    if baseline["range_without_step"] == "FAIL":
        fixed = observe("proposed-sampling-repair", repair)
        require(all(v == "PASS" for v in fixed.values()), "proposed repair did not satisfy the frozen finite panel")
        final = observe("final-original-restoration", original)
        require(final == baseline, "final original source did not reproduce the counterexample")
        (output / "proposed-sampling-repair.patch").write_text(
            subprocess.check_output(["git", "-C", str(root), "diff", revisions[0], revisions[-2], "--", demo.EXPORTER], text=True))
    for number, revision in enumerate(revisions):
        demo.git(root, "update-ref", f"refs/mathgraph/export-contract-{number}", revision)
    demo.git(root, "bundle", "create", str(output / "consumer.bundle"),
             *[f"refs/mathgraph/export-contract-{n}" for n in range(len(revisions))], "^" + demo.FIXED)
    report = {"status": "WARRANTED_BOUNDED_NATIVE_MECHANICS", "upstream_revision": demo.FIXED,
              "contract_sha256": hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest(),
              "native_invocations": len(list((output / "native-logs").glob("*.json"))),
              "stages": stages, "new_claim_owner_adoption": "PENDING",
              "repository_adequacy": "UNRESOLVED", "reviewer_time_advantage": "UNMEASURED",
              "boundary": "Author-proposed finite expectations and known seeded faults on an instrumented own fork; existing preparation shim and separate consumer crate. No independent owner approval, blinding, whole-suite audit or advantage over equally informed CI."}
    (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.output), indent=2))
