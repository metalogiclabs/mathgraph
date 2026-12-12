"""Return edit feedback promptly while one worker per session verifies its latest snapshot."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import subprocess
import sys

from . import codex_hook as hook


def lease(directory):
    fd = os.open(directory / "worker", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return fd


def pending(job):
    return {k: job[k] for k in ("adoption", "snapshot", "generation")} | {
        "status": "PENDING"
    }


def inspect(state, event, *, submit):
    session = event.get("session_id")
    if not isinstance(session, str) or not session:
        raise ValueError("missing session identity")
    directory = state / ("deferred-" + hook.digest(session.encode()))
    path = directory / "request.json"
    # The verifier holds the regular assurance lock. The dispatch lock only protects short updates.
    with hook.locked(directory):
        config = hook.read_json(state / "adoption.json")
        root = Path(config["root"])
        cwd = event.get("cwd") or os.environ.get("DEVIN_PROJECT_DIR")
        if not cwd or not Path(cwd).resolve().is_relative_to(root):
            return None
        if hook.digest(
            hook.dump({k: v for k, v in config.items() if k != "id"}).encode()
        ) != config["id"] or not hook.controller_intact(config):
            return {
                "status": "UNKNOWN",
                "reason": "adopted controller or declaration changed",
            }
        current = hook.snapshot(root, config["inputs"], config.get("python_imports"))
        signature = hook.digest(hook.dump(current).encode())
        job = hook.read_json(path) if path.is_file() else {}
        same = job.get("adoption") == config["id"] and job.get("snapshot") == signature
        if same and "result" in job:
            if submit and job["delivered"]:
                if hook.replay_status(job["result"]) != 2:
                    return None
                same = False  # an unavailable witness can recover on a later event
            else:
                if submit:
                    job["delivered"] = True
                    hook.save(path, job)
                return job["result"]
        if not submit:
            if same:
                fd = lease(directory)
                if fd is None:
                    return pending(job)
                os.close(fd)
                reason = "verification worker stopped before completing this request"
            else:
                reason = "no submitted verification for the current snapshot"
            return {
                "status": "UNKNOWN",
                "snapshot": signature,
                "adoption": config["id"],
                "reason": reason,
            }
        if not same:
            if "task" not in config and job.get("adoption") != config["id"] and current == config["inputs"]:
                return None
            job = {
                "snapshot": signature,
                "adoption": config["id"],
                "generation": job.get("generation", 0) + 1,
                "event": {
                    "cwd": str(root),
                    "session_id": session,
                    "hook_event_name": "PostToolUse",
                    "tool_name": str(event.get("tool_name", ""))[:150],
                },
            }
            hook.save(path, job)
        fd = lease(directory)
        if fd is not None:
            try:
                subprocess.Popen(
                    [
                        sys.executable,
                        "-I",
                        "-m",
                        "mathgraph_check.deferred",
                        str(state),
                        str(directory),
                        str(fd),
                    ],
                    pass_fds=(fd,),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            finally:
                os.close(fd)
        return pending(job)


def work(state, directory, fd):
    path = directory / "request.json"
    while True:
        with hook.locked(directory):
            job = hook.read_json(path)
            if "result" in job:
                os.close(fd)
                return
        try:
            result = hook.inspect_edit(state, job["event"], replay=True)
            if (
                not result
                or result.get("adoption") != job["adoption"]
                or result.get("snapshot") != job["snapshot"]
            ):
                result = {
                    "status": "UNKNOWN",
                    "reason": (result or {}).get(
                        "reason", "worktree changed before verification completed"
                    ),
                }
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            result = {"status": "UNKNOWN", "reason": str(error)[:200]}
        with hook.locked(directory):
            current = hook.read_json(path)
            if current["generation"] != job["generation"]:
                continue
            result = {
                **result,
                "requested_snapshot": job["snapshot"],
                "adoption": job["adoption"],
                "generation": job["generation"],
            }
            hook.save(path, {**job, "result": result, "delivered": False})
            # Release ownership inside the dispatch lock so an arriving request can always start a worker.
            os.close(fd)
            return


if __name__ == "__main__":
    work(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
