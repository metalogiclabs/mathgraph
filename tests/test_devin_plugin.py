"""Exercise the packaged command boundary, not a native Devin client."""
import json
import os
import re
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
        self.registration, = config["PostToolUse"]
        action, = self.registration["hooks"]
        self.command = action["command"]
        self.env = dict(os.environ, MATHGRAPH_DEVIN_STATE=str(self.state),
                        MATHGRAPH_DEVIN_PYTHON=sys.executable,
                        DEVIN_PROJECT_DIR=str(self.root))

    def fire(self, *, process=None, event_cwd=None, **changes):
        env = dict(self.env, **changes)
        event = {"hook_event_name": "PostToolUse", "tool_name": "edit",
                 "session_id": "plugin-contract", "prompt_id": "turn-one"}
        if event_cwd is not None:
            event["cwd"] = str(event_cwd)
        run = subprocess.run(["sh", "-c", self.command], input=json.dumps(event),
                             capture_output=True, text=True, env=env,
                             cwd=process or self.root, timeout=30, check=True)
        return json.loads(run.stdout)

    def context(self, **changes):
        result = self.fire(**changes)["hookSpecificOutput"]
        self.assertEqual(result["hookEventName"], "PostToolUse")
        return result["additionalContext"]

    def test_package_identity(self):
        manifest = json.loads((PLUGIN / ".devin-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], "mathgraph-assurance")
        self.assertEqual(manifest["version"], "0.2.0")
        self.assertEqual(manifest["platforms"], ["local"])
        self.assertTrue(0 < len(manifest["shortDescription"].strip()) <= 40)
        self.assertTrue(manifest["setup"]["steps"])
        self.assertTrue((PLUGIN / "skills/assurance/SKILL.md").is_file())
        self.assertTrue(re.fullmatch(self.registration["matcher"], "edit"))
        self.assertIsNone(re.fullmatch(self.registration["matcher"], "read"))

    def test_unconfigured_is_inert(self):
        self.assertEqual(self.fire(MATHGRAPH_DEVIN_STATE=""), {})

    def test_invalid_engine_unknown(self):
        self.assertIn("UNKNOWN", self.context(MATHGRAPH_DEVIN_PYTHON="/not/a/python"))
        self.assertIn("UNKNOWN", self.context(MATHGRAPH_DEVIN_PYTHON="python"))

    def test_unrelated_checkout_is_inert(self):
        self.data.write_text("west")
        self.assertEqual(self.fire(DEVIN_PROJECT_DIR=str(self.base)), {})

    def test_explicit_work_root_with_different_host_project(self):
        self.data.write_text("west")
        scope = dict(DEVIN_PROJECT_DIR=str(self.base), MATHGRAPH_DEVIN_WORK_ROOT=str(self.root))
        self.assertEqual(self.fire(process=self.base, **scope), {})
        self.assertEqual(self.fire(event_cwd=self.base, **scope), {})
        self.assertEqual(self.fire(MATHGRAPH_DEVIN_WORK_ROOT=str(self.base)), {})
        self.assertIn('"direction": "FAIL"', self.context(**scope))

    def test_fail_pass_unknown_and_audit(self):
        self.assertEqual(self.fire(), {})
        self.data.write_text("west")
        failure = self.context()
        self.assertIn('"direction": "FAIL"', failure)
        self.assertIn("east", failure)
        self.assertIn("west", failure)
        self.data.write_text("east")
        self.assertIn('"direction": "PASS"', self.context())
        parked = self.checker.rename(self.base / "withdrawn")
        self.assertIn("UNKNOWN", self.context())
        parked.rename(self.checker)
        self.assertIn('"direction": "PASS"', self.context())
        self.assertEqual(self.fire(), {})

        def invoke(mode, session):
            result = subprocess.run(
                [sys.executable, "-I", "-m", "mathgraph_check.codex_hook",
                 mode, "--state", str(self.state), "--session", session],
                capture_output=True, text=True, check=True, timeout=30,
            )
            return json.loads(result.stdout)

        replay = invoke("check", "independent")
        self.assertEqual(replay["results"]["direction"]["status"], "PASS")
        native = invoke("audit", "plugin-contract")
        manual = invoke("audit", "independent")
        self.assertEqual(native["status"], "VERIFIED")
        self.assertEqual(manual["status"], "VERIFIED")
        rows = native["entries"]
        self.assertEqual([row["kind"] for row in rows], ["PostToolUse"] * 4)
        receipts = [row["receipt"] for row in rows]
        self.assertEqual(
            [r["status"] if "status" in r else r["results"]["direction"]["status"]
             for r in receipts],
            ["FAIL", "PASS", "UNKNOWN", "PASS"],
        )
        final, = manual["entries"]
        self.assertEqual(final["kind"], "Replay")
        self.assertIsNone(final["parent"])
        self.assertEqual(final["receipt"], replay)
        self.assertEqual(replay["snapshot"], receipts[-1]["snapshot"])
        self.assertEqual({r["adoption"] for r in receipts}, {replay["adoption"]})


if __name__ == "__main__":
    unittest.main()
