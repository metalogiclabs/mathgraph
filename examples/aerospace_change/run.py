"""Prospective external ANISE change check using native matrices and assurance history.

Start from a clean disposable checkout at the frozen base. No upstream source is
patched. Local instrumentation commits remain distinct from external revisions.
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
import threading

from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server
from mathgraph_check.assurance_store import verify_export

FROZEN_CONTRACT_COMMIT = "0efb48584c923307d1932b52cf83edf020f93881"
CONTRACT_SHA256 = "53a2507734243527e519c77d0588acd93e5645592eed4bda3dc130a962362e1a"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(root, output, lockfile, browser=False):
    root, output = root.resolve(), output.resolve()
    require(not output.is_relative_to(root), "evidence must be outside the consumer")
    output.mkdir(parents=True, exist_ok=False)
    here = Path(__file__).resolve().parent
    contract_bytes = (here / "contract.json").read_bytes()
    require(hashlib.sha256(contract_bytes).hexdigest() == CONTRACT_SHA256, "frozen contract differs")
    contract = json.loads(contract_bytes)
    variants = [contract["target_variant"], *contract["control_variants"]]

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE, text=True).strip()

    def commit(message):
        git("add", "-f", ".mathgraph")
        git("-c", "user.name=MathGraph external change check", "-c", "user.email=research@example.invalid",
            "commit", "-qm", message)
        require(not git("status", "--porcelain"), "instrumented tree must be clean")
        return git("rev-parse", "HEAD")

    def check_external_source(upstream):
        changed = git("diff", "--name-only", upstream).splitlines()
        require(all(path.startswith(".mathgraph/") for path in changed), "external source differs beyond instrumentation")

    require(git("rev-parse", "HEAD") == contract["base"] and not git("status", "--porcelain"), "requires exact clean base")
    native = root / ".mathgraph/native"
    native.mkdir(parents=True)
    (root / ".mathgraph/contract.json").write_bytes(contract_bytes)
    shutil.copyfile(here / "probe.rs", native / "main.rs")
    (native / "Cargo.toml").write_text('''[package]
name = "mathgraph-anise-probe"
version = "0.1.0"
edition = "2024"
license = "MPL-2.0"
[workspace]
[dependencies]
anise = { path = "../../anise", features = ["analysis"] }
hifitime = "4.3.1"
serde_json = "1"
[[bin]]
name = "mathgraph-anise-probe"
path = "main.rs"
[profile.dev]
debug = 0
incremental = false
''')
    shutil.copyfile(lockfile, native / "Cargo.lock")
    toolchain = {tool: subprocess.check_output([tool, "--version", "--verbose"], text=True) for tool in ("cargo", "rustc")}
    (root / ".mathgraph/toolchain.json").write_text(json.dumps(toolchain, indent=2) + "\n")
    inputs = ["Cargo.toml", "anise/Cargo.toml", "anise/src/", ".mathgraph/native/",
              ".mathgraph/contract.json", ".mathgraph/toolchain.json"]
    claims = {v: f"{v} construction yields proper rotations for 28 frozen Unit(Fixed(seed)) perpendicular seed pairs" for v in variants}
    manifest = {"version": 1, "claims": claims, "routes": [{"conclusion": v, "inputs": inputs} for v in variants]}
    (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(manifest, indent=2) + "\n")
    instrumentation = output / "instrumentation-private"
    shutil.copytree(root / ".mathgraph", instrumentation)
    checker = output / "native-witness"
    checker.write_text("#!" + sys.executable + "\n" + (here / "witness.py").read_text())
    checker.chmod(0o755)
    revisions = {}
    observations = {}

    def measure(stage):
        build = subprocess.run(["cargo", "build", "--locked", "-j", "2", "--manifest-path", str(native / "Cargo.toml")],
                               cwd=output, capture_output=True, text=True)
        (output / (stage + "-build.stdout")).write_text(build.stdout)
        (output / (stage + "-build.stderr")).write_text(build.stderr)
        require(build.returncode == 0, stage + " build UNKNOWN; inspect retained compiler output")
        measured = {}
        for variant in variants:
            result = subprocess.run([str(checker), variant], cwd=root, capture_output=True, text=True)
            measured[variant] = {"status": {0: "PASS", 1: "FAIL"}.get(result.returncode, "UNKNOWN"),
                                 "observation": json.loads(result.stdout) if result.returncode in (0, 1) else None,
                                 "execution_error": result.stderr if result.returncode not in (0, 1) else ""}
        observations[stage] = measured
        (output / (stage + "-observations.json")).write_text(json.dumps(measured, indent=2) + "\n")
        print(json.dumps({"stage": stage, "statuses": {k: v["status"] for k, v in measured.items()}}), flush=True)

    revisions["base"] = commit("Instrument external base with frozen proper-rotation probe")
    check_external_source(contract["base"])
    git("update-ref", "refs/mathgraph/observed-base", revisions["base"])
    measure("base")
    git("checkout", "--detach", contract["head"])
    shutil.copytree(instrumentation, root / ".mathgraph")
    revisions["head"] = commit("Instrument unmodified external head with identical rotation probe")
    check_external_source(contract["head"])
    measure("head")
    require(all(row["status"] == "PASS" for row in observations["head"].values()),
            "head cannot serve as a passing native-adoption baseline; raw results retained")
    state = output / "adoption-private"
    hook.adopt(root, state, checker, 700)
    server = make_server(output / "assurance-private.sqlite", secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    credentials = server.store.create_project("anise-rotation", "External ANISE proper-rotation assurance", "nyx-space/anise")
    origin = f"http://127.0.0.1:{server.server_port}"
    endpoint = "/api/v1/projects/anise-rotation"
    head, previous = None, None
    events = {}

    def publish(stage, reviewed=False):
        nonlocal head, previous
        data = collect(state, previous=previous, purpose=contract["requirement"],
                       conditions=["Frozen contract " + FROZEN_CONTRACT_COMMIT, "Identical scalar oracle, 28 fixtures and lock; upstream default features"],
                       unresolved=contract["unresolved"])
        event = request(origin, endpoint + "/branches/main/events", credentials["write_token"],
                        {"parent": head, "kind": "observation", "reason": stage, "reviewed": reviewed, **data})
        current = request(origin, endpoint + "/branches/main", credentials["read_token"])
        head, previous = event["id"], data["contract"]
        events[stage] = {"event": head, "consumer_commit": data["source"]["commit"],
                         "claims": {cid: row["status"] for cid, row in current["claims"].items()}}

    try:
        # Local adoption requires a passing baseline. Prospective raw measurement
        # above was base -> head; service history then compares head -> base -> head.
        publish("head adopted after prospective measurements", reviewed=True)
        git("checkout", "--detach", revisions["base"])
        publish("external base rechecked")
        git("checkout", "--detach", revisions["head"])
        publish("external head rechecked")
        require(events["external base rechecked"]["claims"] == {k: v["status"] for k, v in observations["base"].items()}, "base replay disagrees")
        require(events["external head rechecked"]["claims"] == {k: v["status"] for k, v in observations["head"].items()}, "head replay disagrees")
        history = request(origin, endpoint + "/branches/main/history", credentials["read_token"])
        bundle = {"schema": 1, "events": history["events"]}
        (output / "history.json").write_text(json.dumps(bundle, indent=2) + "\n")
        integrity = verify_export(bundle, head)
        difference = request(origin, endpoint + "/compare?before=" + events["external base rechecked"]["event"]
                             + "&after=" + events["external head rechecked"]["event"], credentials["read_token"])
        require(not difference["contract_changed"], "external comparison must retain the adopted requirement")
        (output / "change-diff.json").write_text(json.dumps(difference, indent=2) + "\n")
        if browser:
            from playwright.sync_api import sync_playwright, expect
            with sync_playwright() as pw:
                b = pw.chromium.launch()
                page = b.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin)
                page.locator("#project").fill("anise-rotation")
                page.locator("#token").fill(credentials["read_token"])
                page.locator("#load").click()
                expect(page.locator("#verdict")).to_contain_text("PASS")
                page.locator("#before").select_option(events["external base rechecked"]["event"])
                page.locator("#after").select_option(events["external head rechecked"]["event"])
                page.locator("#compare").click()
                expect(page.locator("#difference")).to_contain_text("unchanged")
                expect(page.locator("#difference")).to_contain_text("XZ")
                require(not errors, "browser errors occurred")
                page.locator("#token").fill("")
                page.screenshot(path=str(output / "review.png"), full_page=True)
                b.close()
        git("bundle", "create", str(output / "consumer.bundle"), "HEAD", "refs/mathgraph/observed-base",
            "^" + contract["base"], "^" + contract["head"])
        git("bundle", "verify", str(output / "consumer.bundle"))
        native_logs = [json.loads(p.read_text()) for p in (output / "native-logs").glob("*.json")]
        require(all(row["status"] in ("PASS", "FAIL") for row in native_logs), "native execution gaps remain")
        require({row["inputs_sha256"][".mathgraph/contract.json"] for row in native_logs} == {CONTRACT_SHA256}, "contract changed during execution")
        report = {"status": "WARRANTED_BOUNDED", "external_pr": contract["external_repository"] + "/pull/933",
                  "external_revisions": {k: contract[k] for k in ("base", "head")}, "consumer_revisions": revisions,
                  "frozen_contract_commit": FROZEN_CONTRACT_COMMIT, "contract_sha256": CONTRACT_SHA256,
                  "observations": {stage: {v: row["status"] for v, row in rows.items()} for stage, rows in observations.items()},
                  "events": events, "history": integrity, "native_executions": len(native_logs),
                  "fixtures_per_variant": len(contract["fixtures"]), "toolchain": toolchain,
                  "probe_sha256": hashlib.sha256((here / "probe.rs").read_bytes()).hexdigest(),
                  "checker_sha256": hashlib.sha256(checker.read_bytes()).hexdigest(),
                  "lock_sha256": hashlib.sha256((native / "Cargo.lock").read_bytes()).hexdigest(),
                  "browser": "PASS" if browser else "NOT_RUN", "unresolved": contract["unresolved"],
                  "boundary": "Prospective public-change check after title exposure; not a blinded trial or independent team-operated pilot. Native finite matrix cases, no ephemeris or mission trajectory validation. Source instrumentation commits are distinct from unmodified external code."}
        (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
        return report
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lockfile", type=Path, required=True)
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.output, args.lockfile, args.browser), indent=2))
