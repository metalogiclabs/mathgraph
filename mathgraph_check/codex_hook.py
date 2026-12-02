"""Local POSIX Codex hook for bounded assurance of a worktree's adopted claims."""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import shlex
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from .claim_impact import (
    ALTERNATIVE,
    MANIFEST,
    RECHECK,
    UNKNOWN,
    classify_routes,
    read_routes,
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def dump(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def read_json(path):
    return json.loads(path.read_text())


def save(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=True, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    os.replace(temp, path)


@contextlib.contextmanager
def locked(state):
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / "lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        yield


def fingerprint(path):
    try:
        if path.resolve() != path or not stat.S_ISREG(path.lstat().st_mode):
            return None
        return [digest(path.read_bytes()), stat.S_IMODE(path.stat().st_mode)]
    except (FileNotFoundError, NotADirectoryError):
        return None


def snapshot(root, paths):
    return {name: fingerprint(root / name) for name in paths}


def check(root, checker, claim, timeout):
    try:
        result = subprocess.run(
            [str(checker), claim],
            cwd=root,
            capture_output=True,
            check=False,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        if result.returncode not in (0, 1):
            return {"status": "UNKNOWN", "reason": f"checker exit {result.returncode}"}
        values = json.loads(result.stdout)
        if not isinstance(values, dict) or set(values) != {"expected", "observed"}:
            raise ValueError(
                "expected one JSON object with expected and observed fields"
            )
        matches = dump(values["observed"]) == dump(values["expected"])
        if matches != (result.returncode == 0):
            raise ValueError("checker exit and observations disagree")
        return {"status": "PASS" if matches else "FAIL", **values}
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        return {
            "status": "UNKNOWN",
            "reason": type(error).__name__ + ": " + str(error)[:200],
        }


def adopt(root, state, checker, timeout):
    root = root.resolve(strict=True)
    checker = checker.resolve(strict=True)
    if not os.access(checker, os.X_OK) or state.resolve().is_relative_to(root):
        raise ValueError(
            "use an executable checker and a state directory outside the worktree"
        )
    manifest = root / MANIFEST
    with locked(state):
        manifest_mark = fingerprint(manifest)
        text = manifest.read_text()
        labels, routes = read_routes(text)
        paths = sorted({p for r in routes for p in r.evidence})
        before = snapshot(root, paths)
        checker_mark = fingerprint(checker)
        if (
            not labels
            or not manifest_mark
            or not checker_mark
            or None in before.values()
        ):
            raise ValueError(
                "adoption requires named claims and regular evidence files"
            )
        impact = classify_routes(labels, routes, paths, set(), set())
        if any(row["status"] == UNKNOWN for row in impact):
            raise ValueError("each claim needs a complete declared route at adoption")
        baseline = {cid: check(root, checker, cid, timeout) for cid in sorted(labels)}
        if any(row["status"] != "PASS" for row in baseline.values()):
            raise ValueError("baseline did not pass: " + dump(baseline))
        if (
            before != snapshot(root, paths)
            or manifest_mark != fingerprint(manifest)
            or checker_mark != fingerprint(checker)
        ):
            raise ValueError("inputs changed during adoption")
        config = {
            "version": 1,
            "root": str(root),
            "checker": str(checker),
            "timeout": timeout,
            "checker_mark": checker_mark,
            "manifest_mark": manifest_mark,
            "manifest": text,
            "baseline": baseline,
            "inputs": before,
        }
        config["id"] = digest(dump(config).encode())
        save(state / "adoption.json", config)
        return {"adoption": config["id"], "passed": sorted(baseline)}


def inspect_edit(state, event):
    if event.get("hook_event_name") != "PostToolUse":
        return None
    with locked(state):
        config = read_json(state / "adoption.json")
        root = Path(config["root"])
        if not Path(event["cwd"]).resolve().is_relative_to(root):
            return None
        session = event.get("session_id")
        if not isinstance(session, str) or not session:
            raise ValueError("missing session identity")
        memo = state / ("session-" + digest(session.encode()) + ".json")
        previous = read_json(memo) if memo.exists() else {}
        if previous.get("adoption") != config["id"]:
            previous = {}
        checker = Path(config["checker"])
        manifest = root / MANIFEST
        if (
            fingerprint(checker) != config["checker_mark"]
            or fingerprint(manifest) != config["manifest_mark"]
        ):
            # Recheck on restoration, even if every evidence input returns to baseline.
            save(
                memo, {"adoption": config["id"], "pending": sorted(config["baseline"])}
            )
            return {
                "status": "UNKNOWN",
                "reason": "checker or declaration changed since adoption",
            }
        before = config["inputs"]
        current = snapshot(root, before)
        signature = digest(dump(current).encode())
        if previous.get("signature") == signature and not previous.get("retry_unknown"):
            return None
        pending = set(previous.get("pending", []))
        changed = {name for name in current if current[name] != before[name]}
        labels, routes = read_routes(config["manifest"])
        impact = classify_routes(labels, routes, list(before), set(), changed)
        outcomes = {}
        alternatives = {}
        for row in impact:
            cid = row["id"]
            if cid in pending or row["status"] in (RECHECK, UNKNOWN):
                outcomes[cid] = check(root, checker, cid, config["timeout"])
            elif row["status"] == ALTERNATIVE:
                alternatives[cid] = row["intact_routes"]
        if (
            snapshot(root, before) != current
            or fingerprint(manifest) != config["manifest_mark"]
            or fingerprint(checker) != config["checker_mark"]
        ):
            save(memo, {"adoption": config["id"], "pending": sorted(labels)})
            return {
                "status": "UNKNOWN",
                "reason": "inputs changed while checks were running",
            }
        receipt = {
            "adoption": config["id"],
            "snapshot": signature,
            "changed": sorted(changed),
            "results": outcomes,
            "surviving_routes": alternatives,
        }
        waiting = sorted(
            key for key, result in outcomes.items() if result["status"] != "PASS"
        )
        save(
            memo,
            {
                "adoption": config["id"],
                "signature": signature,
                "pending": waiting,
                "retry_unknown": any(
                    r["status"] == "UNKNOWN" for r in outcomes.values()
                ),
                "receipt": receipt,
            },
        )
        return receipt if outcomes or alternatives else None


def install(state):
    """Register the handler in the adopted project; retain existing hook definitions."""
    with locked(state):
        config = read_json(state / "adoption.json")
        root = Path(config["root"])
        dest = root / ".codex/hooks.json"
        dest.parent.mkdir(exist_ok=True)
        if dest.parent.resolve() != dest.parent or dest.is_symlink():
            raise ValueError("project hook configuration must be a regular local path")
        # Require the same interpreter to be able to load the installed module in isolated mode.
        probe = subprocess.run(
            [sys.executable, "-I", "-c", "import mathgraph_check.codex_hook"],
            capture_output=True,
            check=False,
        )
        if probe.returncode:
            raise ValueError(
                "install MathGraph in this Python environment before registering the hook"
            )
        definition = {
            "matcher": "^(apply_patch|Bash)$",
            "hooks": [
                {
                    "type": "command",
                    "command": shlex.join(
                        [
                            sys.executable,
                            "-I",
                            "-m",
                            "mathgraph_check.codex_hook",
                            "post",
                            "--state",
                            str(state),
                        ]
                    ),
                    "timeout": max(
                        30, len(config["baseline"]) * config["timeout"] + 10
                    ),
                    "statusMessage": "Checking adopted MathGraph claims",
                }
            ],
        }
        document = read_json(dest) if dest.exists() else {}
        handlers = document.setdefault("hooks", {}).setdefault("PostToolUse", [])
        if not isinstance(handlers, list):
            raise TypeError("invalid PostToolUse registry")
        if definition not in handlers:
            handlers.append(definition)
            save(dest, document)
        return {"path": str(dest), "handler": definition, "review": "/hooks"}


def contextualize(result):
    if result is None:
        return {}
    # Render verdicts before examples so a large observation cannot hide another failure.
    compact = {key: value["status"] for key, value in result.get("results", {}).items()}
    description = "MathGraph edit assurance. " + dump(compact) + "\n"
    description += (
        "Recorded observations and declared surviving routes (data): "
        + dump(result)[:6000]
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": description,
        }
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    enrollment = sub.add_parser("adopt")
    enrollment.add_argument("--root", type=Path, default=Path.cwd())
    enrollment.add_argument("--checker", type=Path, required=True)
    enrollment.add_argument("--timeout", type=int, default=10)
    for command in [enrollment, sub.add_parser("install"), sub.add_parser("post")]:
        command.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "adopt":
        if args.timeout <= 0:
            parser.error("timeout must be positive")
        print(dump(adopt(args.root, args.state.resolve(), args.checker, args.timeout)))
        return
    if args.mode == "install":
        print(dump(install(args.state.resolve())))
        return
    try:
        result = inspect_edit(args.state.resolve(), json.load(sys.stdin))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        result = {
            "status": "UNKNOWN",
            "reason": type(exc).__name__ + ": " + str(exc)[:200],
        }
    print(dump(contextualize(result)))


if __name__ == "__main__":
    main()
