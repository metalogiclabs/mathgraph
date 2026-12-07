"""Qualify real Nyx export observations through the installed MathGraph service.

Requires an untouched checkout of the accepted Nyx merge, Rust, and an installed
MathGraph package. Creates a local research branch; never pushes or modifies upstream.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

NYX_MERGE = "71e31c137bfe2fea641a21455febb84c936fc409"
NYX_PARENT = "09ab47dd4233ad3b80efc64479bf5339739b5570"
EXPORTER = "nyx-core/src/md/trajectory/traj.rs"
LABELS = {
    "filtered-frame": "Filtered Parquet export/import preserves the selected row's frame, position and velocity",
    "mixed-refusal": "A mixed-frame selection receives the explicit single-frame-format refusal",
    "homogeneous": "Homogeneous export/import preserves both rows' frames, positions and velocities",
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run(root, work, target, lockfile):
    root, work, target = root.resolve(), work.resolve(), target.resolve()
    require(not work.is_relative_to(root) and not target.is_relative_to(root), "outputs must be outside Nyx")
    work.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "CARGO_TARGET_DIR": str(target), "NYX_ASSURANCE_WORK": str(work),
           "MATHGRAPH_ASSURANCE_ADMIN_TOKEN": secrets.token_urlsafe(32)}

    def command(*args, cwd=work):
        return subprocess.check_output(list(args), cwd=cwd, env=env, text=True, stderr=subprocess.PIPE).strip()

    def git(*args):
        return command("git", "-C", str(root), *args)

    require(git("rev-parse", "HEAD") == NYX_MERGE, "requires the exact accepted Nyx merge")
    require(not git("status", "--porcelain"), "requires a clean Nyx checkout")
    git("switch", "-c", "mathgraph-assurance-" + secrets.token_hex(4))
    git("config", "user.name", "MathGraph native research replay")
    git("config", "user.email", "research@example.invalid")
    native = root / ".mathgraph/native"
    native.mkdir(parents=True)
    here = Path(__file__).resolve().parent
    shutil.copyfile(here / "probe.rs", native / "main.rs")
    toolchain = {tool: subprocess.check_output([tool, "--version", "--verbose"], env=env, text=True)
                 for tool in ("cargo", "rustc")}
    (native / "toolchain.json").write_text(json.dumps(toolchain, indent=2) + "\n")
    (native / "Cargo.toml").write_text('''[package]
name = "mathgraph-nyx-probe"
version = "0.1.0"
edition = "2024"
license = "AGPL-3.0-or-later"
[workspace]
[dependencies]
nyx-space = { path = "../../nyx-core" }
anise = { version = "0.10.6", features = ["analysis"] }
serde_json = "1"
[[bin]]
name = "mathgraph-nyx-probe"
path = "main.rs"
[profile.dev]
debug = 0
incremental = false
''')
    if lockfile:
        shutil.copyfile(lockfile, native / "Cargo.lock")
    else:
        command("cargo", "generate-lockfile", "--manifest-path", str(native / "Cargo.toml"))
    for claim in LABELS:
        path = root / f".mathgraph/nyx-cases/{claim}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"second_frame": "EARTH_J2000" if claim == "homogeneous" else "IAU_EARTH_FRAME",
                                    "select_second_only": claim == "filtered-frame"}) + "\n")
    inputs = ["Cargo.toml", "nyx-core/Cargo.toml", "nyx-core/src/", ".mathgraph/native/"]
    manifest = {"version": 1, "claims": LABELS,
                "routes": [{"conclusion": c, "inputs": inputs + [f".mathgraph/nyx-cases/{c}.json"]} for c in LABELS]}
    (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checker = work / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" + (here / "witness.py").read_text().split("\n", 1)[1])
    checker.chmod(0o755)

    def commit(message):
        git("add", ".mathgraph", EXPORTER)
        git("commit", "-qm", message)
        require(not git("status", "--porcelain"), "consumer tree is dirty")
        return git("rev-parse", "HEAD")

    baseline_revision = commit("Adopt native Nyx #615 finite frame contracts")
    # Build outside witness timeout, then every observation invokes Cargo again.
    build = subprocess.run(["cargo", "build", "--locked", "--manifest-path", str(native / "Cargo.toml"), "-j", "2"],
                           cwd=work, env=env, capture_output=True)
    (work / "build.stdout").write_bytes(build.stdout)
    (work / "build.stderr").write_bytes(build.stderr)
    require(build.returncode == 0, "native build failed; inspect build.stderr")
    state = work / "state"

    def cli(*args):
        return json.loads(command(sys.executable, "-m", "mathgraph_check.codex_hook", *args))

    cli("adopt", "--root", str(root), "--state", str(state), "--checker", str(checker), "--timeout", "600")
    database = work / "assurance.sqlite"
    server = subprocess.Popen([sys.executable, "-m", "mathgraph_check.codex_hook", "serve", "--database", str(database), "--port", "0"],
                              cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    milestones = {}
    try:
        started = json.loads(server.stdout.readline())
        service = "http://127.0.0.1:" + str(started["port"])
        creds = cli("project", "--service", service, "--id", "nyx-frame", "--title", "Nyx trajectory frame assurance", "--repository", "nyx-space/nyx")
        env["MATHGRAPH_ASSURANCE_TOKEN"] = creds["write_token"]
        common = ("--service", service, "--project", "nyx-frame")

        def record(key, value):
            (work / (key + ".json")).write_text(json.dumps(value, indent=2) + "\n")
            milestones[key] = {"event": value["event"], "status": value["current"]["status"],
                               "claims": {k: v["status"] for k, v in value["current"]["claims"].items()}}
            print(json.dumps({"milestone": key, **milestones[key]}), flush=True)
            return value

        def publish(key, *extra):
            return record(key, cli("publish", *common, "--state", str(state), "--reason", key, *extra))

        first = publish("baseline", "--reviewed", "--purpose", "Preserve the accepted Nyx #615 frame contract on the declared finite fixtures",
                        "--condition", "Pinned Nyx merge plus declared probe and cases; default Cargo features; recorded Rust toolchain and lockfile",
                        "--unresolved", "No universal export correctness, mission adoption, flight safety or independent-team benefit is established")
        require(first["current"]["status"] == "PASS", "baseline must pass")
        require(first["current"]["outcome_status"] == "UNRESOLVED", "finite observations must not resolve mission claims")
        exporter = root / EXPORTER
        accepted = exporter.read_text()
        start = accepted.index("        let frame = states\n")
        end = accepted.index("        let more_meta =", start)
        require(accepted[start:end].count("Cannot export mixed-frame") == 1, "unexpected repair shape")
        historical = subprocess.check_output(["git", "-C", str(root), "show", NYX_PARENT + ":" + EXPORTER]).decode()
        reconstructed = accepted[:start] + "        let frame = self.states[0].frame();\n" + accepted[end:]
        comment = "        // Parquet has one Frame metadata value for the entire exported table.\n        // It must describe the states actually selected for export, not an\n        // excluded earlier state. Mixed-frame tables cannot be represented.\n"
        require(reconstructed.replace(comment, "") == historical, "historical exporter differs beyond the accepted fix")
        exporter.write_text(historical)
        regression_revision = commit("Replay historical pre-615 exporter logic only")
        failed = publish("historical-regression")
        require({c: v["status"] for c, v in failed["current"]["claims"].items()} == {
            "filtered-frame": "FAIL", "mixed-refusal": "FAIL", "homogeneous": "PASS"}, "wrong regression verdicts")
        exporter.write_text(accepted)
        repair_revision = commit("Restore accepted Nyx exporter logic byte for byte")
        require(exporter.read_bytes() == subprocess.check_output(["git", "-C", str(root), "show", NYX_MERGE + ":" + EXPORTER]), "repair source mismatch")
        repaired = publish("repair")
        require(repaired["current"]["status"] == "PASS", "repair must pass")
        withdrawn = record("withdrawal", cli("withdraw", *common, "--path", ".mathgraph/nyx-cases/filtered-frame.json", "--reason", "Withdraw selected-row fixture evidence for review"))
        require({c: v["status"] for c, v in withdrawn["current"]["claims"].items()} == {
            "filtered-frame": "UNKNOWN", "mixed-refusal": "PASS", "homogeneous": "PASS"}, "withdrawal must be selective")
        restored = publish("fresh-replay")
        require(restored["current"]["status"] == "PASS", "fresh replay must restore support")
        mismatch = cli("service-status", *common, "--revision", "f" * 40)
        (work / "unmeasured-revision.json").write_text(json.dumps(mismatch, indent=2) + "\n")
        require(mismatch["status"] == "UNKNOWN", "unmeasured revision must stay UNKNOWN")
        difference = cli("diff", *common, "--before", first["event"], "--after", failed["event"])
        (work / "regression-diff.json").write_text(json.dumps(difference, indent=2) + "\n")
        require(not difference["contract_changed"], "regression must not silently alter adopted requirement")
        require(difference["claims"]["filtered-frame"]["after_status"] == "FAIL", "diff missed failure")
        cli("history", *common, "--out", str(work / "history.json"))
        integrity = cli("verify-history", "--file", str(work / "history.json"), "--head", restored["event"])
        require(integrity["events"] == 5, "expected five retained history events")
        cli("backup", "--database", str(database), "--out", str(work / "backup.sqlite"))
        # Private review launcher credentials stay outside exportable evidence.
        (work / "review-private.json").write_text(json.dumps({"read_token": creds["read_token"], "project": "nyx-frame"}))
        os.chmod(work / "review-private.json", 0o600)
        receipt = {"status": "QUALIFIED_BOUNDED", "nyx_upstream": NYX_MERGE,
                   "revisions": {"baseline": baseline_revision, "regression": regression_revision, "repair": repair_revision},
                   "toolchain": toolchain, "probe_sha256": hashlib.sha256((native / "main.rs").read_bytes()).hexdigest(),
                   "lock_sha256": hashlib.sha256((native / "Cargo.lock").read_bytes()).hexdigest(),
                   "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   "witness_sha256": hashlib.sha256(checker.read_bytes()).hexdigest(),
                   "milestones": milestones, "unmeasured_revision": "UNKNOWN", "history_integrity": integrity,
                   "boundary": "Real Nyx Rust export/import, selected finite cases, installed MathGraph CLI and HTTP service. Producer observations, not independent attestation or flight assurance."}
        (work / "qualification.json").write_text(json.dumps(receipt, indent=2) + "\n")
        git("bundle", "create", str(work / "nyx-source.bundle"), NYX_MERGE + "..HEAD")
        print(json.dumps(receipt, indent=2), flush=True)
        return receipt
    finally:
        server.terminate()
        server.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nyx", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--lockfile", type=Path)
    args = parser.parse_args()
    run(args.nyx, args.directory, args.target, args.lockfile)
