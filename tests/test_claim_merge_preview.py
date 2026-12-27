"""Exercise the published claim engine against a real two-parent Git merge."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from mathgraph_check.claim_impact import compare, MANIFEST


class MergePreview(unittest.TestCase):
    def test_adopted_routes(self):
        with tempfile.TemporaryDirectory() as root:
            previous = os.getcwd()
            try:
                os.chdir(root)
                def git(*args):
                    return subprocess.check_output(["git", *args], text=True).strip()

                git("init", "-q", "-b", "base")
                git("config", "user.email", "test@example.invalid")
                git("config", "user.name", "Test")
                names = ["total", "receipt", "currency", "backup", "cycle"]
                routes = [
                    ("total", "tax.py", []), ("receipt", "receipt.py", ["total"]),
                    ("currency", "currency.py", []), ("backup", "tax.py", []),
                    ("backup", "currency.py", []), ("cycle", "currency.py", ["cycle"])
                ]
                Path(MANIFEST).parent.mkdir()
                Path(MANIFEST).write_text(json.dumps(dict(
                    version=1, claims={n:n for n in names},
                    routes=[dict(conclusion=n, inputs=[p], premises=q) for n,p,q in routes])))
                for _, path, _ in routes:
                    Path(path).write_text("baseline")
                git("add", ".")
                git("commit", "-qm", "Adopt")
                git("branch", "proposal")
                Path("base-only").touch()
                git("add", ".")
                git("commit", "-qm", "Advance base")
                base = git("rev-parse", "HEAD")
                git("checkout", "-q", "proposal")
                Path("tax.py").unlink()
                Path(MANIFEST).unlink()
                git("commit", "-qam", "Withdraw")
                for restored in (False, True):
                    if restored:
                        git("checkout", base, "--", "tax.py")
                        git("commit", "-qm", "Restore")
                    head = git("rev-parse", "proposal")
                    git("checkout", "-q", "--detach", base)
                    git("merge", "--no-ff", "-qm", "Preview", head)
                    self.assertEqual(git("show", "-s", "--format=%P"), base+" "+head)
                    report = compare(base, "HEAD")
                    self.assertTrue(report["declaration_changed"])
                    expected = dict.fromkeys(names, "No declared impact")
                    expected["cycle"] = "Unknown"
                    if not restored:
                        expected.update(total="Recheck", receipt="Recheck",
                                        backup="Alternative route intact")
                    self.assertEqual({r["id"]:r["status"] for r in report["claims"]}, expected)
                    git("checkout", "-q", "proposal")
            finally:
                os.chdir(previous)
