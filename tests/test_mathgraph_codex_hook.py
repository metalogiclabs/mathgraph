import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mathgraph_check import codex_hook as hook


class EditHookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = Path(temp.name).resolve()
        self.root, self.state = directory / "repo", directory / "state"
        self.root.mkdir()
        self.data = self.root / "subject"
        self.data.write_text("east")
        (self.root / "a").write_text("direct receipt")
        (self.root / "b").write_text("second receipt")
        manifest = self.root / hook.MANIFEST
        manifest.parent.mkdir()
        manifest.write_text(
            json.dumps(
                {
                    "version": 1,
                    "claims": {"second": "second item"},
                    "routes": [
                        {"conclusion": "second", "inputs": ["subject", name]}
                        for name in ("a", "b")
                    ],
                }
            )
        )
        self.checker = directory / "check"
        self.checker.write_text(
            "#!" + sys.executable + "\n"
            "import json, pathlib, sys\n"
            "value = pathlib.Path('subject').read_text()\n"
            "print(json.dumps({'expected':'east','observed':value}))\n"
            "sys.exit(0 if value == 'east' else 1)\n"
        )
        self.checker.chmod(0o755)
        self.re_adopt()
        self.event = {
            "hook_event_name": "PostToolUse",
            "tool_name": "apply_patch",
            "session_id": "editor",
            "cwd": str(self.root),
        }

    def re_adopt(self):
        return hook.adopt(self.root, self.state, self.checker, 3)

    def fire(self, **changes):
        return hook.inspect_edit(self.state, {**self.event, **changes})

    def test_failure_and_immediate_restoration_with_model_feedback(self):
        self.assertIsNone(self.fire())
        self.data.write_text("west")
        receipt = self.fire()
        self.assertEqual(
            receipt["results"]["second"],
            {"status": "FAIL", "expected": "east", "observed": "west"},
        )
        response = hook.contextualize(receipt)["hookSpecificOutput"]
        self.assertEqual(response["hookEventName"], "PostToolUse")
        self.assertIn('"second": "FAIL"', response["additionalContext"])
        self.assertIsNone(self.fire())
        self.data.write_text("east")
        self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")

    def test_two_clients_and_unrelated_read(self):
        self.assertIsNone(self.fire(cwd=str(self.state)))
        self.data.write_text("north")
        self.assertIsNotNone(self.fire())
        self.assertIsNotNone(self.fire(session_id="another"))
        self.assertIsNone(self.fire(tool_name="Bash"))

    def test_alternative_and_loss_of_last_receipt(self):
        (self.root / "a").unlink()
        first = self.fire()
        self.assertEqual(first["results"], {})
        self.assertEqual(
            first["surviving_routes"]["second"][0]["inputs"], ["b", "subject"]
        )
        (self.root / "b").unlink()
        self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")

    def test_unknown_retries_without_source_edit(self):
        self.data.write_text("west")
        with patch.object(
            hook, "check", return_value={"status": "UNKNOWN", "reason": "timeout"}
        ):
            self.assertEqual(self.fire()["results"]["second"]["status"], "UNKNOWN")
        self.assertEqual(self.fire()["results"]["second"]["status"], "FAIL")

    def test_changed_checker_and_declaration_fail_closed_then_replay(self):
        manifest = self.root / hook.MANIFEST
        for path in [self.checker, manifest]:
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            self.assertEqual(self.fire()["status"], "UNKNOWN")
            path.write_bytes(original)
            self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")

    def test_changes_during_validation_are_unknown(self):
        self.data.write_text("west")

        def change(*args):
            self.data.write_text("north")
            return {"status": "PASS", "observed": "east", "expected": "east"}

        with patch.object(hook, "check", side_effect=change):
            self.assertEqual(self.fire()["status"], "UNKNOWN")
        self.assertEqual(self.fire()["results"]["second"]["observed"], "north")

    def test_bad_adoption_retains_previous_baseline(self):
        before = (self.state / "adoption.json").read_bytes()
        self.data.write_text("west")
        with self.assertRaises(ValueError):
            self.re_adopt()
        self.assertEqual((self.state / "adoption.json").read_bytes(), before)

    def test_invalid_exit_malformed_output_and_timeout(self):
        for raw, code in [
            ("noop", 0),
            ('{"expected":true,"observed":1}', 0),
            ('{"expected":1,"observed":1}', 1),
            ("", 2),
        ]:
            with patch.object(
                subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], code, raw, ""),
            ):
                self.assertEqual(
                    hook.check(self.root, self.checker, "second", 3)["status"],
                    "UNKNOWN",
                )
        with patch.object(
            subprocess, "run", side_effect=subprocess.TimeoutExpired("check", 3)
        ):
            self.assertEqual(
                hook.check(self.root, self.checker, "second", 3)["status"], "UNKNOWN"
            )

    def test_duplicate_notification_and_failed_adoption_under_concurrency(self):
        from concurrent.futures import ThreadPoolExecutor

        self.data.write_text("west")
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda _: self.fire(), range(2)))
        self.assertEqual(sum(r is not None for r in replies), 1)
        with self.assertRaises(ValueError):
            hook.adopt(self.root, self.root / "state", self.checker, 3)

    def test_install_is_idempotent_and_preserves_other_handler(self):
        target = self.root / ".codex/hooks.json"
        target.parent.mkdir()
        other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}
        target.write_text(json.dumps({"hooks": {"PostToolUse": [other]}}))
        with patch.object(
            subprocess, "run", return_value=subprocess.CompletedProcess([], 0)
        ):
            first = hook.install(self.state)
            self.assertEqual(hook.install(self.state), first)
        handlers = json.loads(target.read_text())["hooks"]["PostToolUse"]
        self.assertEqual(handlers, [other, first["handler"]])
