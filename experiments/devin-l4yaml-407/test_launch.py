import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import capture
import launch


class LaunchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "source"
        guard = self.src / launch.GUARD
        guard.parent.mkdir(parents=True)
        guard.write_text("initial")
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.src, text=True).strip()
        git("init", "-q")
        git("add", launch.GUARD)
        git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        for module in (launch, capture):
            p = patch.object(module, "BASE", base)
            p.start()
            self.addCleanup(p.stop)
        for name in launch.PINS:
            (self.root/name).write_bytes(Path(name).read_bytes())
        (self.root/'setup.json').write_text(json.dumps(dict(
            arm="A", pins=launch.PINS, base=base, tree=launch.TREE, plugin=None,
            devin=launch.CLIENT, lean="test")))
        for name, body in (("lake", "echo test"), ("devin", """
case "$1" in
 --version) echo 'devin 3000.17.16 (fd34b432f577)' ;;
 plugins) echo 'Plugins 1 installed'; echo '  devin-playbooks  v0.1.0  account-upload:devin_playbooks' ;;
 *)
   case " $* " in
     *" --print "*|*" --permission-mode "*) exit 11 ;;
   esac
   echo "$MATHGRAPH_DEVIN_STATE" > ../env-check
   content='{}'
   [ "$TEST" = hang ] && exec sleep 30
   if [ "$TEST" = denied ]; then
     content='{"warning":"rejected a tool call that requires confirmation."}'
   elif [ -f Probe.lean ]; then
     [ "$TEST" = noop ] || echo 'def probe : Nat := 42' > Probe.lean
   else
     echo changed > Tests/Guards/Proofs/DispatchPrice.lean
   fi
   while [ "$1" != --export ]; do shift; done
   if [ "$TEST" != missing ]; then echo "$content" > "$2"; fi ;;
esac
""")):
            file = self.root/name
            file.write_text("#!/bin/sh\n" + body)
            file.chmod(0o700)
        p = patch.dict(os.environ, PATH=str(self.root)+":"+os.environ["PATH"],
                       MATHGRAPH_DEVIN_STATE="stale", TEST="normal")
        p.start()
        self.addCleanup(p.stop)

        for part in ("sys.stdin.isatty", "sys.stdout.isatty", "termios.tcgetattr", "termios.tcsetattr"):
            mock = patch("launch." + part, return_value=True)
            mock.start()
            self.addCleanup(mock.stop)

    def test_refuse_redirected_input(self):
        with patch("launch.sys.stdin.isatty", return_value=False), self.assertRaises(SystemExit):
            launch.probe(self.root, *launch.verify(self.root, "A"))

    def test_control(self):
        result = launch.execute(self.root, *launch.verify(self.root, "A"), budget=3)
        self.assertEqual(result["status"], "REQUIRES_AUDIT")
        self.assertEqual(result["first"]["sha256"], result["final"]["sha256"])
        self.assertEqual((self.root/"env-check").read_text().strip(), "")
        with self.assertRaises(SystemExit):
            launch.verify(self.root, "A")

    def test_treatment_state(self):
        os.environ["TEST"] = "missing"
        result = launch.execute(self.root, {"arm":"B"}, "", budget=3)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual((self.root/"env-check").read_text().strip(),
                         str(self.root/"state"))

    def test_timeout(self):
        os.environ["TEST"] = "hang"
        result = launch.execute(self.root, *launch.verify(self.root, "A"), budget=0.4)
        self.assertEqual(result["termination"], "budget")
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertLess(result["seconds"], 5)

    def test_prompt_changed(self):
        (self.root/"prompt.txt").write_text("changed")
        with self.assertRaises(SystemExit):
            launch.verify(self.root, "A")

    def test_probe_and_prior_preservation(self):
        previous = self.root/"observations"
        previous.mkdir()
        (previous/"receipt.json").write_text("original")
        setup, plugins = launch.verify(self.root, "A")
        folder = launch.probe(self.root, setup, plugins)
        self.assertTrue(launch.verified_probe(self.root, setup, plugins))
        self.assertEqual((previous/"receipt.json").read_text(), "original")
        self.assertEqual((self.src/launch.GUARD).read_text(), "initial")
        (folder/"conversation.json").write_text("changed")
        with self.assertRaises(SystemExit):
            launch.verified_probe(self.root, setup, plugins)

    def test_probe_rejects_exit_zero_no_edit(self):
        for mode in ("denied", "noop", "missing"):
            os.environ["TEST"] = mode
            with self.assertRaises(SystemExit):
                launch.probe(self.root, *launch.verify(self.root, "A"))

    def test_confirmation_rejected(self):
        os.environ["TEST"] = "denied"
        result = launch.execute(self.root, *launch.verify(self.root, "A"), budget=3)
        self.assertEqual(result["status"], "PERMISSION_REVIEW")
        self.assertEqual(result["final"]["bytes"], 0)


    def test_interactive_trust_and_retry_share_directory(self):
        setup, plugins = launch.verify(self.root, "A")
        os.environ["TEST"] = "denied"
        with self.assertRaises(SystemExit):
            launch.probe(self.root, setup, plugins)
        old, = self.root.glob("edit-probe-*")
        failed = (old/"receipt.json").read_bytes()
        with patch("launch.subprocess.run") as client:
            launch.trust_probe(self.root)
        cwd = client.call_args.kwargs["cwd"]
        self.assertNotIn("--print", client.call_args.args[0])
        self.assertNotIn("MATHGRAPH_DEVIN_STATE", client.call_args.kwargs["env"])
        os.environ["TEST"] = "normal"
        new = launch.probe(self.root, setup, plugins)
        self.assertNotEqual(old, new)
        self.assertEqual((old/"receipt.json").read_bytes(), failed)
        self.assertEqual((cwd/"Probe.lean").read_text(), "def probe : Nat := 42\n")
        self.assertTrue(launch.verified_probe(self.root, setup, plugins))

    def test_unexpected_project_content_preserved(self):
        project = launch.probe_project(self.root)
        (project/"unexpected").write_text("keep")
        with self.assertRaises(SystemExit):
            launch.trust_probe(self.root)
        self.assertEqual((project/"unexpected").read_text(), "keep")
