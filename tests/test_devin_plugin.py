"""Exercise the packaged command boundary, not a native Devin client."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mathgraph_check import codex_hook as hook

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/devin"


class DevinPluginTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mathgraph plugin ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "subject"
        self.root.mkdir()
        self.state = self.base / "private state"
        self.data = self.root / "value.txt"
        self.data.write_text("east")
        manifest = self.root / hook.MANIFEST
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({
            "version": 1,
            "claims": {"direction": "The adopted direction is east"},
            "routes": [{"conclusion": "direction", "inputs": ["value.txt"]}],
        }))
        self.checker = self.base / "witness"
        self.checker.write_text(
            "#!/usr/bin/env python3\n"
            "import json, pathlib, sys\n"
            "value = pathlib.Path('value.txt').read_text()\n"
            "print(json.dumps({'expected':'east','observed':value}))\n"
            "sys.exit(0 if value == 'east' else 1)\n"
        )
        self.checker.chmod(0o755)
        hook.adopt(self.root, self.state, self.checker, 3)
        config = json.loads((PLUGIN / "hooks.json").read_text())
        self.command = config["PostToolUse"][0]["hooks"][0]["command"]
        self.env = dict(os.environ, MATHGRAPH_DEVIN_STATE=str(self.state),
                        MATHGRAPH_DEVIN_PYTHON=sys.executable,
                        DEVIN_PROJECT_DIR=str(self.root))

    def fire(self, **changes):
        env = dict(self.env, **changes)
        event = {"hook_event_name": "PostToolUse", "tool_name": "edit",
                 "session_id": "plugin-contract", "prompt_id": "turn-one"}
        run = subprocess.run(["sh", "-c", self.command], input=json.dumps(event),
                             capture_output=True, text=True, env=env,
                             cwd=self.root, timeout=30, check=True)
        return json.loads(run.stdout)

    def context(self, **changes):
        result = self.fire(**changes)["hookSpecificOutput"]
        self.assertEqual(result["hookEventName"], "PostToolUse")
        return result["additionalContext"]

    def test_package_identity(self):
        manifest = json.loads((PLUGIN / ".devin-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], "mathgraph-assurance")
        self.assertTrue((PLUGIN / "skills/assurance/SKILL.md").is_file())

    def test_unconfigured_is_inert(self):
        self.assertEqual(self.fire(MATHGRAPH_DEVIN_STATE=""), {})

    def test_invalid_engine_unknown(self):
        self.assertIn("UNKNOWN", self.context(MATHGRAPH_DEVIN_PYTHON="/not/a/python"))
        self.assertIn("UNKNOWN", self.context(MATHGRAPH_DEVIN_PYTHON="python"))

    def test_unrelated_checkout_is_inert(self):
        self.data.write_text("west")
        self.assertEqual(self.fire(DEVIN_PROJECT_DIR=str(self.base)), {})

    def test_fail_pass_unknown_and_audit(self):
        self.assertEqual(self.fire(), {})
        self.data.write_text("west")
        failure = self.context()
        self.assertIn('"direction": "FAIL"', failure)
        self.assertIn("east", failure)
        self.assertIn("west", failure)
        self.data.write_text("east")
        self.assertIn('"direction": "PASS"', self.context())
        self.checker.unlink()
        self.assertIn("UNKNOWN", self.context())
        audit = subprocess.run([sys.executable, "-I", "-m", "mathgraph_check.codex_hook",
                                "audit", "--state", str(self.state), "--session",
                                "plugin-contract"], capture_output=True, text=True,
                               check=True, timeout=30)
        self.assertEqual(json.loads(audit.stdout)["status"], "VERIFIED")


if __name__ == "__main__":
    unittest.main()
