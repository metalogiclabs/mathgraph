"""Exercise the installed service through a real Git and witness lifecycle.

The consumer is an illustrative three-contract fixture, not an external customer.
Generated state and receipts must live outside the source repository.
"""
import argparse
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path


def run(directory):
    directory.mkdir(parents=True, exist_ok=False)
    root, state = directory / "consumer", directory / "state"
    root.mkdir()
    env = {**os.environ, "MATHGRAPH_ASSURANCE_ADMIN_TOKEN": secrets.token_urlsafe(32)}

    def command(*args, **kwargs):
        return subprocess.check_output(list(args), text=True, stderr=subprocess.PIPE, **kwargs).strip()

    def git(*args):
        return command("git", "-C", str(root), *args)

    def commit(message):
        git("add", ".")
        git("commit", "-qm", message)

    def cli(*args):
        return json.loads(command(sys.executable, "-m", "mathgraph_check.codex_hook", *args, env=env))

    git("init", "-q")
    git("config", "user.name", "MathGraph lifecycle fixture")
    git("config", "user.email", "fixture@example.invalid")
    values = {"position": "east", "units": "metres", "identity": "a\\0b"}
    for cid, value in values.items():
        (root / cid).write_text(value)
    manifest = root / ".mathgraph" / "claim-dependencies.json"
    manifest.parent.mkdir()
    declaration = {"version": 1,
                   "claims": {"position": "Index one returns east", "units": "Keep metres", "identity": "Keep complete key identity"},
                   "routes": [{"conclusion": cid, "inputs": [cid]} for cid in values]}
    manifest.write_text(json.dumps(declaration))
    witness = directory / "witness"

    def write_witness():
        witness.write_text("#!" + sys.executable + "\nimport json,pathlib,sys\n"
                           + "expected=" + repr(values) + "[sys.argv[1]]\n"
                           + "actual=pathlib.Path(sys.argv[1]).read_text()\n"
                           + "print(json.dumps({'expected':expected,'observed':actual}))\n"
                           + "sys.exit(0 if actual==expected else 1)\n")
        witness.chmod(0o755)

    write_witness()
    commit("Adopt three example consumer requirements")
    cli("adopt", "--root", str(root), "--state", str(state), "--checker", str(witness))
    db = directory / "assurance.sqlite"
    server = subprocess.Popen([sys.executable, "-m", "mathgraph_check.codex_hook", "serve",
                               "--database", str(db), "--port", "0"],
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        started = json.loads(server.stdout.readline())
        service = "http://127.0.0.1:" + str(started["port"])
        creds = cli("project", "--service", service, "--id", "consumer", "--title", "Three consumer requirements", "--repository", "fixture/consumer")
        env["MATHGRAPH_ASSURANCE_TOKEN"] = creds["write_token"]
        common = ("--service", service, "--project", "consumer")
        milestones = {}

        def publish(key, *extra):
            result = cli("publish", *common, "--state", str(state), "--reason", key, *extra)
            milestones[key] = {"head": result["event"], "status": result["current"]["status"],
                               "claims": {cid: row["status"] for cid, row in result["current"]["claims"].items()},
                               "contract_changed": result["contract_changed"]}
            return result

        first = publish("baseline", "--reviewed", "--purpose", "Retain three explicitly adopted consumer behaviors")
        assert first["current"]["status"] == "PASS"
        (root / "position").write_text("west")
        commit("Introduce a position regression")
        failed = publish("regression")
        assert failed["current"]["claims"]["position"]["status"] == "FAIL"
        assert failed["current"]["claims"]["units"]["status"] == "PASS"
        withdrawn = cli("withdraw", *common, "--path", "units", "--reason", "Request a review of unit evidence")
        assert withdrawn["current"]["claims"]["units"]["status"] == "UNKNOWN"
        assert withdrawn["current"]["claims"]["identity"]["status"] == "PASS"
        (root / "position").write_text("east")
        commit("Restore position behavior")
        repaired = publish("repair")
        assert repaired["current"]["status"] == "PASS"
        values["position"] = "north"
        (root / "position").write_text("north")
        declaration["claims"]["position"] = "Index one returns north"
        manifest.write_text(json.dumps(declaration))
        write_witness()
        commit("Intentionally change the adopted convention")
        cli("adopt", "--root", str(root), "--state", str(state), "--checker", str(witness))
        try:
            publish("unreviewed change")
            raise AssertionError("unreviewed contract was admitted")
        except subprocess.CalledProcessError:
            pass
        adopted = publish("reviewed requirement change", "--reviewed")
        assert adopted["contract_changed"] and adopted["current"]["status"] == "PASS"
        bundle = directory / "history.json"
        cli("history", *common, "--out", str(bundle))
        integrity = cli("verify-history", "--file", str(bundle), "--head", adopted["event"])
        assert integrity["events"] == 5
        mismatch = cli("service-status", *common, "--revision", "f" * 40)
        assert mismatch["status"] == "UNKNOWN"
        difference = cli("diff", *common, "--before", first["event"], "--after", adopted["event"])
        assert difference["claims"]["position"]["before"] != difference["claims"]["position"]["after"]
        backup = directory / "backup.sqlite"
        cli("backup", "--database", str(db), "--out", str(backup))
        from mathgraph_check.assurance_store import Store

        assert Store(backup).current("consumer", "main")["head"] == adopted["event"]
        report = {"status": "QUALIFIED_BOUNDED", "milestones": milestones,
                  "selective_withdrawal": "UNKNOWN only for withdrawn unit evidence; independent identity survives",
                  "unreviewed_requirement": "REJECTED", "unmeasured_revision": "UNKNOWN",
                  "export": integrity, "backup_head": adopted["event"],
                  "boundary": "Installed CLI and HTTP service over an illustrative Git consumer and actual native witnesses; not an independent customer or universal semantic verifier."}
        (directory / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True, help="new output directory outside the source checkout")
    run(parser.parse_args().directory.resolve())
