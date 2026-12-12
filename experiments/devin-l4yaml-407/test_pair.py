import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import capture
import prepare
from witness import EXPECTED, GUARD, observe


class PairTests(unittest.TestCase):
    def test_pins(self):
        import hashlib
        for name, pin in prepare.PINS.items():
            self.assertEqual(hashlib.sha256((prepare.HERE/name).read_bytes()).hexdigest(), pin)

    def test_clean_guard(self):
        line = "DispatchPrice prodTyped=175 prodSurf=96 prodSpec=58 stepHolders=2128 dispHolders=435 dispTwoCorr=42"
        self.assertEqual(observe(0, line), EXPECTED)
        for invalid in ["", line + "\n" + line, line.replace("435", "436")]:
            self.assertNotEqual(observe(0, invalid), EXPECTED)
        self.assertNotEqual(observe(1, line), EXPECTED)

    def test_first_and_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source"
            guard = src / GUARD
            guard.parent.mkdir(parents=True)
            guard.write_text("initial\n")
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=src, text=True).strip()
            git("init", "-q")
            git("add", GUARD)
            git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "base")
            base = git("rev-parse", "HEAD")
            for name in prepare.PINS:
                (root/name).write_bytes((prepare.HERE/name).read_bytes())
            (root/"setup.json").write_text(json.dumps({"arm":"A", "base":base, "pins":prepare.PINS}))
            edits = iter(["first", "final", None])
            def edit(_):
                value = next(edits)
                if value is None:
                    raise KeyboardInterrupt
                guard.write_text(value + "\n")
            with patch.object(capture, "BASE", base), patch.object(capture.time, "sleep", edit):
                capture.record(root)
            for phase in ("first", "final"):
                self.assertIn("+" + phase, (root/"observations"/phase/"changes.patch").read_text())
            self.assertEqual(git("rev-parse", "HEAD"), base)
