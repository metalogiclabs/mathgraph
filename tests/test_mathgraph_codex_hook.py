import json
import os
import subprocess
import sys
import tempfile
import time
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

    def test_source_directory_follows_an_extraction_and_later_member_edits(self):
        src = self.root / "src"
        src.mkdir()
        (src / "entry").write_text("base")
        (src / "base").write_text("east")
        self.checker.write_text(self.checker.read_text().replace(
            "pathlib.Path('subject').read_text()",
            "(pathlib.Path('src') / pathlib.Path('src/entry').read_text()).read_text()",
        ))
        (self.root / hook.MANIFEST).write_text(json.dumps({
            "version": 1, "claims": {"second": "Default is east"},
            "routes": [{"conclusion": "second", "inputs": ["src/"]}],
        }))
        self.re_adopt()
        self.assertIsNone(self.fire())
        (src / "new").mkdir()
        member = src / "new/value"
        member.write_text("east")
        (src / "entry").write_text("new/value")
        self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")
        member.write_text("west")
        receipt = self.fire()
        self.assertEqual(receipt["results"]["second"]["status"], "FAIL")
        self.assertIn("new/value", receipt["changed_directory_members"]["src/"])
        self.assertIsNone(self.fire())
        member.write_text("east")
        self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")
        (self.root / "extra").write_text("west")
        self.assertIsNone(self.fire())
        (src / "entry").write_text("base")
        member.unlink()
        self.assertIsNone(self.fire())
        self.assertEqual(self.cli("audit", "--session", "editor")[0], 0)

    def test_unavailable_directory_preserves_an_independent_route(self):
        src = self.root / "src"
        src.mkdir()
        (self.root / hook.MANIFEST).write_text(json.dumps({
            "version": 1, "claims": {"first": "Needs source", "second": "Has an alternative"},
            "routes": [{"conclusion": "first", "inputs": ["src/"]},
                       {"conclusion": "second", "inputs": ["src/"]},
                       {"conclusion": "second", "inputs": ["subject"]}],
        }))
        self.re_adopt()
        (src / "linked").symlink_to(self.data)
        result = self.fire()
        self.assertEqual(result["results"]["first"]["status"], "UNKNOWN")
        self.assertIn("second", result["surviving_routes"])
        self.assertEqual(result["unavailable_source_directories"], ["src/"])
        self.assertEqual(self.cli("gate")[0], 2)
        with self.assertRaises(ValueError):
            self.re_adopt()
        (src / "linked").unlink()
        self.assertEqual(self.fire()["results"]["first"]["status"], "PASS")

    def test_directory_changes_during_the_witness_are_unknown(self):
        src = self.root / "src"
        src.mkdir()
        (self.root / hook.MANIFEST).write_text(json.dumps({
            "version": 1, "claims": {"second": "Default is east"},
            "routes": [{"conclusion": "second", "inputs": ["src/"]}],
        }))
        self.re_adopt()
        (src / "one").write_text("one")
        def changing_check(*args):
            (src / "two").write_text("two")
            return {"status": "PASS", "expected": "east", "observed": "east"}
        with patch.object(hook, "check", side_effect=changing_check):
            self.assertEqual(self.fire()["status"], "UNKNOWN")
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

    def cli(self, mode, *args, event=None, env=None):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "mathgraph_check.codex_hook",
                mode,
                "--state",
                str(self.state),
                *args,
            ],
            input=json.dumps(event) if event is not None else "",
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
            check=False,
        )
        return result.returncode, json.loads(result.stdout)

    def test_python_import_uses_the_selected_source_and_reports_an_unsupported_package(
        self,
    ):
        for directory in ("override", "base"):
            (self.root / directory).mkdir()
        original = self.root / "base/units.py"
        original.write_text("value = 42")
        manifest = {
            "version": 2,
            "claims": {"second": "Default remains 42"},
            "routes": [{"conclusion": "second", "inputs": ["base/units.py"]}],
            "python_imports": {
                "base/units.py": {"module": "units", "roots": ["override", "base"]}
            },
        }
        (self.root / hook.MANIFEST).write_text(json.dumps(manifest))
        self.checker.write_text(
            "#!" + sys.executable + "\nimport json,sys\nsys.dont_write_bytecode=True\n"
            "sys.path[:0]=['override','base']\nfrom units import value\n"
            "print(json.dumps({'expected':42,'observed':value}));sys.exit(int(value!=42))\n"
        )
        self.re_adopt()
        new = self.root / "override/units.py"
        (new.parent / "unused.py").write_text("value=0")
        self.assertIsNone(self.fire())
        new.write_text("value = 41")
        result = self.fire()
        self.assertEqual(result["results"]["second"]["status"], "FAIL")
        self.assertEqual(
            result["selected_python_imports"]["base/units.py"]["current"],
            "override/units.py",
        )
        original.write_text("value=42")
        self.assertIsNone(self.fire())
        new.unlink()
        self.assertEqual(self.fire()["results"]["second"]["status"], "PASS")
        package = new.with_suffix("")
        package.mkdir()
        (package / "__init__.py").write_text(
            "raise AssertionError('must never import while resolving')"
        )
        self.assertEqual(self.fire()["results"]["second"]["status"], "UNKNOWN")
        self.assertEqual(self.cli("gate")[0], 2)

    def test_deferred_check_reports_pending_and_discards_superseded_completion(self):
        blocker = self.root / "hold"
        started = self.root / "started"
        self.checker.write_text(
            self.checker.read_text().replace(
                "print(json.dumps",
                "import time\nif pathlib.Path('hold').exists():\n pathlib.Path('started').touch()\n"
                " while pathlib.Path('hold').exists(): time.sleep(.01)\nprint(json.dumps",
            )
        )
        hook.adopt(self.root, self.state, self.checker, 10)
        self.assertEqual(self.cli("install", "--defer")[0], 0)
        self.assertEqual(self.cli("install")[0], 0)
        self.assertEqual(self.cli("install", "--defer")[0], 0)
        definitions = json.loads((self.root / ".codex/hooks.json").read_text())[
            "hooks"
        ]["PostToolUse"]
        self.assertEqual(len(definitions), 1)
        self.assertTrue(definitions[0]["hooks"][0]["command"].endswith(" --defer"))

        def post():
            rc, response = self.cli("post", "--defer", event=self.event)
            self.assertEqual(rc, 0)
            if not response:
                return None
            context = response["hookSpecificOutput"]["additionalContext"]
            return json.loads(
                context.split(
                    "Recorded observations and declared surviving routes (data): "
                )[1]
            )

        def status():
            return self.cli("status", "--session", "editor")[1]

        self.assertIsNone(post())
        blocker.touch()
        self.data.write_text("west")
        try:
            first = post()
            self.assertEqual(first["status"], "PENDING")
            deadline = time.monotonic() + 5
            while not started.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(started.exists())
            self.assertEqual(status()["snapshot"], first["snapshot"])
            self.data.write_text("east")
            self.assertEqual(status()["status"], "UNKNOWN")
            second = post()
            self.assertEqual(second["status"], "PENDING")
            self.assertGreater(second["generation"], first["generation"])
            self.assertEqual(post()["generation"], second["generation"])
        finally:
            blocker.unlink(missing_ok=True)
        deadline = time.monotonic() + 8
        result = status()
        while result.get("status") == "PENDING" and time.monotonic() < deadline:
            result = status()
        self.assertEqual(result["results"]["second"]["status"], "PASS")
        self.assertEqual(result["snapshot"], second["snapshot"])
        self.assertEqual(post(), result)
        self.assertIsNone(post())
        self.assertEqual(self.cli("audit", "--session", "editor")[0], 0)

    def test_abandoned_deferred_request_can_restart_on_the_same_snapshot(self):
        from mathgraph_check import deferred

        self.data.write_text("west")
        with patch.object(deferred.subprocess, "Popen"):
            first = deferred.inspect(self.state, self.event, submit=True)
        self.assertEqual(first["status"], "PENDING")
        unknown = deferred.inspect(self.state, self.event, submit=False)
        self.assertEqual(unknown["status"], "UNKNOWN")
        self.assertIn("worker stopped", unknown["reason"])
        retried = deferred.inspect(self.state, self.event, submit=True)
        self.assertEqual(first, retried)
        deadline = time.monotonic() + 8
        result = retried
        while result.get("status") == "PENDING" and time.monotonic() < deadline:
            time.sleep(0.02)
            result = deferred.inspect(self.state, self.event, submit=False)
        self.assertEqual(result["results"]["second"]["status"], "FAIL")
        self.assertEqual(result["snapshot"], first["snapshot"])

    def test_history_survives_repair_and_readoption_and_detects_corruption(self):
        self.data.write_text("west")
        self.fire()
        self.data.write_text("east")
        self.fire()
        (self.root / "b").write_text("reviewed replacement")
        new = self.re_adopt()["adoption"]
        self.cli("check", "--session", "editor")
        code, log = self.cli("audit", "--session", "editor")
        self.assertEqual(code, 0)
        rows = log["entries"]
        self.assertEqual(
            [r["receipt"]["results"]["second"]["status"] for r in rows],
            ["FAIL", "PASS", "PASS"],
        )
        self.assertEqual(rows[2]["parent"], rows[1]["id"])
        self.assertNotEqual(rows[0]["receipt"]["adoption"], new)
        self.assertEqual(rows[2]["receipt"]["adoption"], new)
        (self.state / "observations" / (rows[0]["id"] + ".json")).write_text("{}")
        self.assertEqual(self.cli("audit", "--session", "editor")[0], 2)
        self.assertEqual(self.cli("audit", "--session", "unknown-session")[0], 2)

    def test_witness_cannot_change_expected_result_or_substitute_a_case(self):
        self.checker.write_text(
            self.checker.read_text()
            .replace(
                "'expected':'east','observed':value",
                "'expected':value,'observed':value,'case':{'query':'one'}",
            )
            .replace("sys.exit(0 if value == 'east' else 1)", "sys.exit(0)")
        )
        self.re_adopt()
        self.data.write_text("west")
        code, receipt = self.cli("gate")
        self.assertEqual(code, 2)
        self.assertEqual(receipt["results"]["second"]["adopted"]["expected"], "east")
        self.data.write_text("east")
        with patch.object(
            hook,
            "check",
            return_value={
                "status": "PASS",
                "expected": "east",
                "observed": "east",
                "case": None,
            },
        ):
            row = hook.inspect_edit(self.state, self.event, replay=True)["results"][
                "second"
            ]
            self.assertEqual(row["status"], "UNKNOWN")

    def test_named_source_context_and_targeted_fix(self):
        hook.adopt(self.root, self.state, self.checker, 3, ["subject"])
        self.data.write_text("west")
        code, receipt = self.cli("fix", "--claim", "second")
        self.assertEqual(code, 1)
        self.assertIn("+west", receipt["changed_source_excerpts"]["subject"])
        self.assertEqual(
            receipt["recheck_reasons"]["second"]["changed_inputs"], ["subject"]
        )
        self.assertEqual(self.cli("fix", "--claim", "nope")[0], 2)
        self.data.write_text("east")
        self.assertEqual(self.cli("fix", "--claim", "second")[0], 0)
        with self.assertRaises(ValueError):
            hook.adopt(self.root, self.state, self.checker, 3, ["outside"])

    def test_trace_distinguishes_alternative_and_last_support_without_writing_history(
        self,
    ):
        original = hook.trace(self.state, "second")
        self.assertEqual(
            original["claims"][0]["single_inputs_losing_last_route"], ["subject"]
        )
        code, report = self.cli("trace", "--claim", "second", "--withdraw", "a")
        self.assertEqual(code, 0)
        row = report["claims"][0]
        self.assertEqual(row["single_inputs_losing_last_route"], ["b", "subject"])
        self.assertEqual(
            row["intact_routes"], [{"inputs": ["b", "subject"], "premises": []}]
        )
        self.assertFalse(list(self.state.glob("session-*")))
        self.assertTrue((self.root / "a").is_file())
        self.assertEqual(self.cli("trace", "--withdraw", "undeclared")[0], 2)

    def test_exit_status_controls_a_real_follow_on_action(self):
        marker = self.root / "published-preview"
        command = [
            sys.executable,
            "-m",
            "mathgraph_check.codex_hook",
            "gate",
            "--state",
            str(self.state),
        ]
        for subject, expected in [("west", 1), ("east", 0), ("bad-controller", 2)]:
            if subject == "bad-controller":
                self.checker.write_text(self.checker.read_text() + "\n")
            else:
                self.data.write_text(subject)
            marker.unlink(missing_ok=True)
            result = subprocess.run(
                ["sh", "-c", '"$@" >/dev/null && touch "$MARKER"', "sh", *command],
                check=False,
                env={**os.environ, "MARKER": str(marker)},
            )
            self.assertEqual(
                (result.returncode, marker.exists()), (expected, expected == 0)
            )

    def test_adapter_install_and_actual_hook_commands(self):
        import re
        import shlex

        for agent, tool in [
            ("codex", "apply_patch"),
            ("claude", "Edit"),
            ("devin", "edit"),
        ]:
            with patch.object(
                subprocess, "run", return_value=subprocess.CompletedProcess([], 0)
            ):
                result = hook.install(self.state, agent, True, ["publish.preview"])
                self.assertEqual(
                    hook.install(self.state, agent, True, ["publish.preview"]), result
                )
            registry = json.loads(Path(result["path"]).read_text())
            registry = registry if agent == "devin" else registry["hooks"]
            self.assertEqual(len(registry["PreToolUse"]), 1)
            guard = registry["PreToolUse"][0]
            self.assertTrue(re.fullmatch(guard["matcher"], "publish.preview"))
            self.assertFalse(re.fullmatch(guard["matcher"], "publishXpreview"))
            self.assertTrue(re.fullmatch(registry["PostToolUse"][0]["matcher"], tool))
            session = {**self.event, "session_id": agent, "tool_name": tool}
            if agent == "devin":
                del session["cwd"]
            env = {**os.environ, "DEVIN_PROJECT_DIR": str(self.root)}
            self.data.write_text("west")
            _, post = self.cli("post", event=session, env=env)
            self.assertIn(
                '"second": "FAIL"', post["hookSpecificOutput"]["additionalContext"]
            )
            argv = shlex.split(guard["hooks"][0]["command"])
            self.assertEqual(
                argv[-5:], ["guard", "--agent", agent, "--state", str(self.state)]
            )
            event = {
                **session,
                "hook_event_name": "PreToolUse",
                "tool_name": "publish.preview",
            }
            _, reply = self.cli("guard", "--agent", agent, event=event, env=env)
            if agent == "devin":
                self.assertEqual(reply["decision"], "block")
            else:
                self.assertEqual(
                    reply["hookSpecificOutput"]["permissionDecision"], "deny"
                )
            _, stop = self.cli(
                "stop", event={**session, "hook_event_name": "Stop"}, env=env
            )
            self.assertEqual(stop["decision"], "block")
            self.data.write_text("east")
            self.assertEqual(
                self.cli("guard", "--agent", agent, event=event, env=env), (0, {})
            )
            self.assertEqual(
                self.cli("stop", event={**session, "hook_event_name": "Stop"}, env=env),
                (0, {}),
            )

    def test_monitor_detects_external_edit_and_repair(self):
        import selectors

        self.data.write_text("west")
        with subprocess.Popen(
            [
                sys.executable,
                "-m",
                "mathgraph_check.codex_hook",
                "monitor",
                "--state",
                str(self.state),
                "--interval",
                "0.05",
            ],
            stdout=subprocess.PIPE,
            text=True,
        ) as proc:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)
                    for verdict in ("FAIL", "PASS"):
                        self.assertTrue(selector.select(timeout=5))
                        line = json.loads(proc.stdout.readline())
                        self.assertEqual(line["results"]["second"]["status"], verdict)
                        self.data.write_text("east")
            finally:
                proc.terminate()
                proc.wait(timeout=5)

    def test_broken_build_supplies_diagnostic_without_receiving_a_pass(self):
        diagnostic = "x" * 700 + "IndentationError: expected an indented block"
        with patch.object(
            subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 1, "", diagnostic),
        ):
            result = hook.check(self.root, self.checker, "second", 3)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["checker_stderr_tail"], diagnostic[-600:])

    def test_adopted_meaning_is_visible_when_a_source_excerpt_fills_the_raw_receipt(
        self,
    ):
        self.data.write_text("west")
        receipt = self.fire()
        label = "Positions start at one and select the corresponding label."
        receipt["recheck_reasons"]["second"]["claim"] = label
        receipt["changed_source_excerpts"] = {"subject": "content " * 1000}
        context = hook.contextualize(receipt)["hookSpecificOutput"]["additionalContext"]
        summary, raw = context.split(
            "Recorded observations and declared surviving routes (data): "
        )
        self.assertIn(label, summary)
        self.assertLess(summary.index(label), summary.index('"observed": "west"'))
        self.assertNotIn(label, raw)
