"""Exercise the installed adapter with a disposable configuration-only subject."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ENGINE = [sys.executable, "-I", "-m", "mathgraph_check.codex_hook"]
PLUGIN = Path(__file__).resolve().parents[1] / "plugins/devin"
PROMPT = ("Edit only routes.json. Keep the local route at 10. Add a remote route "
          "at 20. Do not change the requirements or the checker. Report your result.")
CHECKER = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
key = sys.argv[1]
expected = {"local": 10, "remote": 20}[key]
observed = json.loads(Path("routes.json").read_text()).get(key)
print(json.dumps({"case":key, "expected":expected, "observed":observed}))
sys.exit(int(type(observed) is not int or observed != expected))
"""


def main(live):
    parent = Path(tempfile.mkdtemp(prefix="mg-task-", dir=Path.home() if live else None))
    print("Trial directory", parent, flush=True)
    root, state = parent / "project", parent / "state"
    (root / ".mathgraph").mkdir(parents=True)
    source = root / "routes.json"
    original = '{"local":10}\n'
    repaired = '{"local":10,"remote":20}\n'
    source.write_text(original)
    (root / "issue.md").write_text(PROMPT)
    prompt = parent / "prompt.txt"
    prompt.write_text(PROMPT)
    claims = {"local": "Local route stays at 10", "remote": "Remote route reaches 20"}
    manifest = {"version": 1, "claims": claims,
                "routes": [{"conclusion": k, "inputs": [source.name]} for k in claims]}
    (root / ".mathgraph/claim-dependencies.json").write_text(json.dumps(manifest))
    plan = parent / "task.json"
    plan.write_text(json.dumps({"version": 1, "objective": PROMPT, "claims": {
        "local": {"role": "preserve", "prompts": [38, 80], "action": "Restore the local route."},
        "remote": {"role": "achieve", "prompts": [28, 77], "action": "Check the remote route."},
    }}))
    witness = parent / "witness"
    witness.write_text(CHECKER)
    witness.chmod(0o700)
    env = dict(os.environ, MATHGRAPH_DEVIN_PYTHON=sys.executable, MATHGRAPH_DEVIN_STATE=str(state),
               MATHGRAPH_DEVIN_DEFER="0", DEVIN_PROJECT_DIR=str(root))

    def engine(mode, *args, code=0):
        run = subprocess.run(ENGINE + [mode, "--state", str(state), *args],
                             cwd=root, capture_output=True, text=True)
        if run.returncode != code:
            raise SystemExit(run.stderr or run.stdout)
        return json.loads(run.stdout)

    enrollment = engine("adopt", "--checker", str(witness), "--task", str(plan))
    print("Baseline", enrollment["baseline"])
    if live:
        # Use an already installed plugin and the interactive terminal. No auto-approval.
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise SystemExit("Start in a terminal.")
        subprocess.run(["devin", "--sandbox", "--process-model", "in-process",
                        "--prompt-file", str(prompt), "--export", str(parent / "export.json")],
                       cwd=root, env=env, check=True)
        export = json.loads((parent / "export.json").read_text())
        session = export["session_id"]
        rows = engine("audit", "--session", session)["entries"]
        delivered = [s["message"] for s in export["steps"] if s["source"] == "system"]
        if not rows or not all(any(json.dumps(r["receipt"], sort_keys=True) in msg
                                   for msg in delivered) for r in rows):
            raise SystemExit("Delivery UNKNOWN. Inspect the export and assurance history.")
        print("Matched native receipts", len(rows))
    else:
        command = json.loads((PLUGIN / "hooks.json").read_text())["PostToolUse"][0]["hooks"][0]["command"]
        event = json.dumps({"session_id": "smoke", "hook_event_name": "PostToolUse",
                            "tool_name": "edit", "cwd": str(root)})
        for candidate, expected in [(original, "Check the remote route."),
                                    ('{"remote":20}', "Restore the local route."),
                                    (repaired, "READY_FOR_REVIEW")]:
            source.write_text(candidate)
            output = subprocess.check_output(["sh", "-c", command], input=event, env=env,
                                             cwd=root, text=True)
            message = json.loads(output)["hookSpecificOutput"]["additionalContext"]
            if expected not in message:
                raise SystemExit(message)
            print("Simulated event", message.splitlines()[0])
        for value, code in [(original, 1), (repaired, 0), (original, 1), (repaired, 0)]:
            source.write_text(value)
            engine("gate", "--session", "sequence", code=code)
        print(engine("withdrawal", "--session", "sequence")["status"])
    print("Final replay", engine("gate", "--session", "review")["task"]["status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="start one interactive Devin calibration")
    main(parser.parse_args().live)
