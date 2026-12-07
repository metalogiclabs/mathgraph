"""Native witness, durable store and real HTTP lifecycle; no fabricated PASS adapters."""
import copy
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server
from mathgraph_check.assurance_store import Conflict, Store, verify_export


class AssuranceServiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name).resolve()
        self.root = self.directory / "repo"
        self.root.mkdir()
        self.state = self.directory / "native-state"
        self.db = self.directory / "assurance.sqlite"
        self.store = Store(self.db)
        self.creds = self.store.create_project("consumer", "Consumer", "example/consumer")
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Assurance test")
        self.labels = {"index": "Index one returns east", "units": "Value retains its units", "identity": "Keys retain identity"}
        for cid, value in {"index": "east", "units": "m", "identity": "a\\0b"}.items():
            (self.root / cid).write_text(value)
        manifest = self.root / hook.MANIFEST
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({"version": 1, "claims": self.labels,
                                       "routes": [{"conclusion": cid, "inputs": [cid]} for cid in self.labels]}))
        self.checker = self.directory / "witness"
        self.checker.write_text("#!" + sys.executable + "\n"
                               "import json,pathlib,sys\n"
                               "expected={'index':'east','units':'m','identity':'a\\\\0b'}[sys.argv[1]]\n"
                               "actual=pathlib.Path(sys.argv[1]).read_text()\n"
                               "print(json.dumps({'expected':expected,'observed':actual}))\n"
                               "sys.exit(0 if actual==expected else 1)\n")
        self.checker.chmod(0o755)
        self.commit("baseline")
        hook.adopt(self.root, self.state, self.checker, 3)

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], stderr=subprocess.PIPE).decode().strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)

    def payload(self, parent=None, reason="native replay", reviewed=False, **kwargs):
        return {"parent": parent, "kind": "observation", "reason": reason, "reviewed": reviewed,
                **collect(self.state, purpose="Preserve the consumer's three adopted behaviors", **kwargs)}

    def baseline(self):
        return self.store.append("consumer", "main", self.payload(reviewed=True))

    def test_lifecycle_repair_requirement_review_restart_and_backup(self):
        first = self.baseline()
        self.assertEqual(self.store.current("consumer", "main")["status"], "PASS")
        (self.root / "index").write_text("west")
        self.commit("regression")
        failed = self.store.append("consumer", "main", self.payload(first["id"]))
        state = self.store.current("consumer", "main")
        self.assertEqual(state["claims"]["index"]["status"], "FAIL")
        self.assertEqual(state["claims"]["identity"]["status"], "PASS")
        (self.root / "index").write_text("east")
        self.commit("repair")
        repaired = self.store.append("consumer", "main", self.payload(failed["id"]))
        self.assertEqual(self.store.compare("consumer", failed["id"], repaired["id"])["claims"]["index"]["after_status"], "PASS")
        # The implementation and witness intentionally move to a different convention.
        self.checker.write_text(self.checker.read_text().replace("'index':'east'", "'index':'north'"))
        (self.root / "index").write_text("north")
        data = json.loads((self.root / hook.MANIFEST).read_text())
        data["claims"]["index"] = "Index one returns north"
        (self.root / hook.MANIFEST).write_text(json.dumps(data))
        self.commit("intentional contract change")
        hook.adopt(self.root, self.state, self.checker, 3)
        change = self.payload(repaired["id"], reason="Maintainer adopts the north convention")
        with self.assertRaises(Conflict):
            self.store.append("consumer", "main", change)
        self.assertEqual(self.store.current("consumer", "main")["head"], repaired["id"])
        change["reviewed"] = True
        adopted = self.store.append("consumer", "main", change)
        comparison = self.store.compare("consumer", repaired["id"], adopted["id"])
        self.assertTrue(comparison["contract_changed"])
        self.assertEqual(comparison["claims"]["index"]["after"], "Index one returns north")
        self.assertEqual(len(Store(self.db).history("consumer", "main")), 4)
        backup = self.directory / "backup.sqlite"
        self.store.backup(backup)
        self.assertEqual(Store(backup).current("consumer", "main")["head"], adopted["id"])
        with self.assertRaises(ValueError):
            self.store.backup(backup)

    def test_withdrawal_is_selective_and_replay_restores_support(self):
        first = self.baseline()
        withdrawn = self.store.append("consumer", "main", {"parent": first["id"], "kind": "withdrawal",
                                                             "reason": "Review of index evidence requested", "paths": ["index"]})
        status = self.store.current("consumer", "main")
        self.assertEqual(status["claims"]["index"]["status"], "UNKNOWN")
        self.assertEqual(status["claims"]["units"]["status"], "PASS")
        diff = self.store.compare("consumer", first["id"], withdrawn["id"])
        self.assertEqual(diff["claims"]["index"]["after_status"], "UNKNOWN")
        self.store.append("consumer", "main", self.payload(withdrawn["id"], reason="Fresh complete replay restores withdrawn observation"))
        self.assertEqual(self.store.current("consumer", "main")["status"], "PASS")

    def test_fork_and_concurrent_writer_conflict(self):
        first = self.baseline()
        fork = self.store.append("consumer", "candidate", self.payload(first["id"]))
        self.assertEqual(len(self.store.refs("consumer")), 2)
        self.assertEqual(self.store.history("consumer", "candidate")[0]["id"], first["id"])
        newer = self.store.append("consumer", "main", self.payload(first["id"]))
        with self.assertRaises(Conflict):
            self.store.append("consumer", "main", self.payload(first["id"]))
        self.assertEqual(self.store.current("consumer", "main")["head"], newer["id"])
        self.assertEqual(self.store.current("consumer", "candidate")["head"], fork["id"])

    def test_unknown_controller_dirty_and_unmeasured_revision(self):
        first = self.baseline()
        revision = first["source"]["commit"]
        self.assertEqual(self.store.current("consumer", "main", revision)["status"], "PASS")
        self.assertEqual(self.store.current("consumer", "main", "f" * 40)["status"], "UNKNOWN")
        (self.root / "index").write_text("east\n")
        dirty = self.store.append("consumer", "main", self.payload(first["id"]))
        self.assertTrue(dirty["source"]["dirty"])
        self.assertEqual(self.store.current("consumer", "main", revision)["status"], "UNKNOWN")
        self.checker.write_text(self.checker.read_text() + "\n# changed checker\n")
        unknown = self.store.append("consumer", "main", self.payload(dirty["id"]))
        self.assertEqual(unknown["receipt"]["status"], "UNKNOWN")
        self.assertEqual(self.store.current("consumer", "main")["status"], "UNKNOWN")

    def test_invalid_receipts_rollback_and_project_isolation(self):
        first = self.baseline()
        base = self.payload(first["id"])
        mutations = []
        incomplete = copy.deepcopy(base)
        del incomplete["receipt"]["results"]["units"]
        mutations.append(incomplete)
        fabricated = copy.deepcopy(base)
        fabricated["receipt"]["results"]["index"]["observed"] = "west"
        mutations.append(fabricated)
        wrong_answer = copy.deepcopy(base)
        wrong_answer["receipt"]["results"]["index"].update(expected="west", observed="west")
        mutations.append(wrong_answer)
        for payload in mutations:
            with self.assertRaises(ValueError):
                self.store.append("consumer", "main", payload)
        self.assertEqual(self.store.current("consumer", "main")["head"], first["id"])
        self.store.create_project("other", "Other", "example/other")
        with self.assertRaises(ValueError):
            self.store.append("other", "main", base)
        with self.assertRaises(PermissionError):
            self.store.authorize("other", self.creds["write_token"])

    def test_hash_chain_detects_corruption(self):
        first = self.baseline()
        with sqlite3.connect(self.db) as db:
            event = db.execute("SELECT body FROM events WHERE id=?", (first["id"],)).fetchone()[0]
            db.execute("UPDATE events SET body=? WHERE id=?", (event.replace("native replay", "modified note"), first["id"]))
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.store.history("consumer", "main")

    def test_measurement_identity_is_not_a_new_requirement(self):
        first = self.baseline()
        hook.adopt(self.root, self.state, self.checker, 4)
        newer = self.store.append("consumer", "main", self.payload(first["id"]))
        self.assertNotEqual(first["contract"]["native_adoption"], newer["contract"]["native_adoption"])
        self.assertEqual(first["contract_version"], newer["contract_version"])
        self.assertFalse(newer["contract_changed"])

    def test_passing_examples_do_not_resolve_an_open_purpose_question(self):
        payload = self.payload(reviewed=True)
        payload["contract"]["unresolved"] = ["Which latency budget does the consumer need?"]
        first = self.store.append("consumer", "main", payload)
        current = self.store.current("consumer", "main")
        self.assertEqual(current["status"], "PASS")
        self.assertEqual(current["outcome_status"], "UNRESOLVED")
        changed = self.payload(first["id"])
        with self.assertRaises(Conflict):
            self.store.append("consumer", "main", changed)
        self.assertEqual(self.store.current("consumer", "main")["event"]["contract"]["unresolved"], payload["contract"]["unresolved"])

    def test_export_is_bound_to_the_retained_head(self):
        first = self.baseline()
        second = self.store.append("consumer", "main", self.payload(first["id"]))
        bundle = {"schema": 1, "events": self.store.history("consumer", "main")}
        self.assertEqual(verify_export(bundle, second["id"])["events"], 2)
        with self.assertRaises(ValueError):
            verify_export(bundle, first["id"])
        bundle["events"][0]["reason"] = "rewritten"
        with self.assertRaises(ValueError):
            verify_export(bundle, second["id"])

    def test_credential_rotation_revokes_previous_access_without_losing_history(self):
        first = self.baseline()
        new = self.store.rotate_project("consumer")
        with self.assertRaises(PermissionError):
            self.store.authorize("consumer", self.creds["write_token"], write=True)
        with self.assertRaises(PermissionError):
            self.store.authorize("consumer", self.creds["read_token"])
        self.store.authorize("consumer", new["read_token"])
        self.store.authorize("consumer", new["write_token"], write=True)
        self.assertEqual(self.store.current("consumer", "main")["head"], first["id"])

    def test_http_credentials_duplicate_keys_and_real_transport(self):
        server = make_server(self.db, "a" * 40, port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = "http://127.0.0.1:" + str(server.server_port)
        base = "/api/v1/projects/consumer/branches/main"
        # Reader cannot publish; writer cannot administer other projects.
        for path, token, body in [(base + "/events", self.creds["read_token"], self.payload(reviewed=True)),
                                  ("/api/v1/projects", self.creds["write_token"], None)]:
            with self.assertRaisesRegex(ValueError, "403"):
                request(url, path, token, body)
        record = request(url, base + "/events", self.creds["write_token"], self.payload(reviewed=True))
        current = request(url, base, self.creds["read_token"])
        self.assertEqual(current["head"], record["id"])
        self.assertNotIn(str(self.root), encoded_json(current))
        self.assertNotIn(self.creds["read_token"], encoded_json(current))
        raw = Request(url + base + "/events", data=b'{"parent":null,"parent":null}',
                      headers={"Authorization": "Bearer " + self.creds["write_token"], "Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as ctx:
            urlopen(raw)
        self.assertEqual(ctx.exception.code, 400)
        with urlopen(url) as response:
            self.assertIn("Version control for assurance", response.read().decode())
            self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])


def encoded_json(value):
    return json.dumps(value, sort_keys=True)


if __name__ == "__main__":
    unittest.main()
