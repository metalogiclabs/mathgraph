import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from mathgraph_check.claim_impact import ALTERNATIVE, INTACT, RECHECK, UNKNOWN, MANIFEST, compare, markdown, read_routes
from mathgraph_check import publish_claim_impact as publisher


def commit(message):
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-qm", message], check=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


class ImpactTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(directory.name)
        subprocess.run(["git", "init", "-q"], check=True)
        for k, v in (("name", "Test"), ("email", "test@example.org")):
            subprocess.run(["git", "config", "user." + k, v], check=True)
        for path in ("common", "caller", "independent", "alt", "α [x]"):
            Path(path).write_text("1")
        self.config = {
            "version": 1, "claims": {k: k for k in ["first", "second", "child", "other", "choice", "cycle", "missing"]},
            "routes": [
                {"conclusion": "first", "inputs": ["common", "caller"]},
                {"conclusion": "second", "inputs": ["common", "α [x]"]},
                {"conclusion": "child", "inputs": ["caller"], "premises": ["first"]},
                {"conclusion": "other", "inputs": ["independent"]},
                {"conclusion": "choice", "inputs": ["caller"], "premises": ["first"]},
                {"conclusion": "choice", "inputs": ["alt"]},
                {"conclusion": "cycle", "inputs": ["common"], "premises": ["cycle"]},
                {"conclusion": "missing", "inputs": ["absent"]},
            ],
        }
        Path(MANIFEST).parent.mkdir()
        Path(MANIFEST).write_text(json.dumps(self.config))
        self.base = commit("adopt")

    def test_shared_change_and_transitive_closure_keep_independent_route(self):
        Path("common").write_text("2")
        report = compare(self.base, commit("dependency"))
        rows = {r["id"]: r for r in report["claims"]}
        self.assertEqual({k: r["status"] for k, r in rows.items()}, {
            "first": RECHECK, "second": RECHECK, "child": RECHECK, "other": INTACT,
            "choice": ALTERNATIVE, "cycle": UNKNOWN, "missing": UNKNOWN})
        self.assertEqual(rows["child"]["via_claims"], ["first"])
        self.assertEqual(rows["first"]["changed_inputs"], ["common"])
        self.assertEqual(rows["choice"]["intact_routes"], [{"inputs": ["alt"], "premises": []}])
        self.assertIn("3 of 7 claims need rechecking", markdown(report))

    def test_unrelated_change_and_restoration(self):
        Path("notes").write_text("unrelated")
        other = commit("unrelated change")
        self.assertFalse(compare(self.base, other)["changed_inputs"])
        Path("common").write_text("2")
        commit("regression")
        Path("common").write_text("1")
        self.assertFalse(compare(self.base, commit("restore"))["changed_inputs"])

    def test_removed_manifest_cannot_hide_rename_or_mode_change(self):
        Path("α [x]").rename("new")
        Path("independent").chmod(0o755)
        Path(MANIFEST).unlink()
        report = compare(self.base, commit("change input and remove declaration"))
        self.assertTrue(report["declaration_changed"])
        self.assertEqual(set(report["changed_inputs"]), {"α [x]", "independent"})
        self.assertEqual([r["id"] for r in report["claims"] if r["status"] == RECHECK], ["other", "second"])

    def test_symlink_does_not_supply_undeclared_target_bytes(self):
        Path("common").unlink()
        Path("common").symlink_to("alt")
        linked = commit("symlink")
        self.assertIn("common", compare(self.base, linked)["changed_inputs"])
        self.assertIn("common", compare(linked, linked)["missing_base_inputs"])

    def test_directory_inputs_across_git_trees_and_overlapping_literal(self):
        src = Path("src [x]")
        src.mkdir()
        (src / "entry").write_text("unchanged")
        self.config["routes"][0]["inputs"] = ["src [x]/", "src [x]/entry"]
        Path(MANIFEST).write_text(json.dumps(self.config))
        adopted = commit("adopt directory and literal")
        Path("src [x]-extra").write_text("unrelated")
        self.assertFalse(compare(adopted, commit("outside"))["changed_inputs"])
        nested = src / "nested"
        nested.mkdir()
        value = nested / "value"
        value.write_text("new")
        add = commit("add new source")
        report = compare(adopted, add)
        self.assertEqual(set(report["changed_inputs"]), {"src [x]/"})
        self.assertEqual(next(r["status"] for r in report["claims"] if r["id"] == "first"), RECHECK)
        value.rename(nested / "renamed")
        moved = commit("rename new source")
        self.assertIn("src [x]/", compare(add, moved)["changed_inputs"])
        (nested / "renamed").unlink()
        recovered = commit("restore original subtree")
        self.assertFalse(compare(adopted, recovered)["changed_inputs"])
        (nested / "link").symlink_to("../entry")
        unsuitable = commit("link is not regular source evidence")
        self.assertIn("src [x]/", compare(unsuitable, unsuitable)["missing_base_inputs"])

    def test_committed_import_roots_conservatively_trigger_on_shadowing(self):
        Path("base").mkdir()
        Path("base/units.py").write_text("value=42")
        self.config["version"] = 2
        self.config["python_imports"] = {"base/units.py": {"module": "units", "roots": ["override", "base"]}}
        self.config["routes"][0]["inputs"] = ["base/units.py"]
        Path(MANIFEST).write_text(json.dumps(self.config))
        base = commit("adopt import")
        Path("override").mkdir()
        Path("override/units.py").write_text("value=41")
        report = compare(base, commit("new import wins"))
        self.assertEqual(report["changed_import_roots"], {"base/units.py": ["override"]})
        self.assertEqual(next(r["status"] for r in report["claims"] if r["id"] == "first"), RECHECK)
        for roots in (["base", "base"], ["../outside", "base"], ["unrelated"], ["base/"], []):
            self.config["python_imports"]["base/units.py"]["roots"] = roots
            with self.assertRaises(ValueError): read_routes(json.dumps(self.config))

    def test_unknown_premise_and_invalid_declaration(self):
        self.config["routes"][0]["premises"] = ["undeclared"]
        Path(MANIFEST).write_text(json.dumps(self.config))
        invalid = commit("bad premise")
        with self.assertRaisesRegex(ValueError, "UNKNOWN_ROUTE_PREMISE"):
            compare(invalid, invalid)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_routes('{"version":1,"version":1}')
        self.config["routes"][0]["inputs"] = ["../other"]
        with self.assertRaisesRegex(ValueError, "relative"):
            read_routes(json.dumps(self.config))

    def test_superseded_run_does_not_publish(self):
        pr = {"state": "open", "base": {"sha": self.base, "repo": {"full_name": "owner/repo"}},
              "head": {"sha": "f" * 40}}
        with patch.object(publisher, "api", return_value=pr) as api:
            publisher.publish("owner/repo", 1, self.base, Path("receipts"))
        self.assertEqual(api.call_count, 1)
        self.assertFalse(Path("receipts").exists())
