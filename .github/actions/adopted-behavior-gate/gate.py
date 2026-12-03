"""Check exact Git revisions with the base witness in a digest-pinned container."""

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

# Use MathGraph from the action revision selected by the caller.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mathgraph_check import codex_hook as hook


def run_gate(repo, base, head, checker, image, timeout, casebook=None):
    if not all(re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", sha) for sha in (base, head)):
        raise ValueError("use full immutable commit SHAs")
    if not re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}", image):
        raise ValueError("the runtime image must be digest-pinned")
    for path in [checker] + ([casebook] if casebook else []):
        if not path or any(p in ("", ".", "..", ".git") for p in path.split("/")):
            raise ValueError("expected a repository-relative checker or casebook path")
    if timeout < 1:
        raise ValueError("timeout must be positive")

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null", *args], text=True
        ).strip()

    for sha in (base, head):
        if git("rev-parse", "--verify", sha + "^{commit}") != sha:
            raise ValueError("revision is not the requested commit")
    subprocess.run(
        ["docker", "pull", "--quiet", image],
        capture_output=True,
        check=True,
        timeout=180,
    )
    with tempfile.TemporaryDirectory() as temp:
        parent = Path(temp)
        root = parent / "checkout"
        state = parent / "state"
        trusted = parent / "witness"
        launcher = parent / "run-witness"
        container = "mathgraph-" + uuid.uuid4().hex
        git("worktree", "add", "--quiet", "--detach", str(root), base)
        try:
            witness = root / checker
            mark = hook.fingerprint(witness)
            if not mark or not mark[1] & 0o111:
                raise ValueError("base witness must be an executable regular file")
            shutil.copyfile(witness, trusted)
            trusted.chmod(0o555)
            runner = [
                "docker",
                "run",
                "--rm",
                "--interactive",
                "--name",
                container,
                "--pull=never",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "--user",
                "65534:65534",
                "--pids-limit",
                "128",
                "--memory",
                "1g",
                "--cpus",
                "2",
                "--tmpfs",
                "/tmp:rw,nosuid,nodev,size=128m",
                "--volume",
                str(root) + ":/work:ro",
                "--volume",
                str(trusted) + ":/mathgraph-witness:ro",
                "--workdir",
                "/work",
                "--entrypoint",
                "/mathgraph-witness",
                image,
            ]
            launcher.write_text("#!/bin/sh\nexec " + shlex.join(runner) + ' "$@"\n')
            launcher.chmod(0o700)
            adopted = hook.adopt(root, state, launcher, timeout, casebook=casebook)
            git("-C", str(root), "checkout", "--quiet", "--detach", head)
            if hook.fingerprint(root / checker) != mark:
                receipt = {
                    "status": "UNKNOWN",
                    "reason": "candidate changed the adopted witness",
                    "adoption": adopted["adoption"],
                }
            else:
                receipt = hook.inspect_edit(
                    state, hook.event_for_command(state, "pr", "Replay"), replay=True
                )
            return hook.replay_status(receipt), receipt
        finally:
            subprocess.run(
                ["docker", "rm", "--force", container],
                capture_output=True,
                check=False,
                timeout=20,
            )
            git("worktree", "remove", "--force", str(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    for key in ("base", "head", "image", "checker"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--casebook")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    try:
        code, receipt = run_gate(
            args.repo,
            args.base,
            args.head,
            args.checker,
            args.image,
            args.timeout,
            args.casebook or None,
        )
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        code, receipt = 2, {"status": "UNKNOWN", "reason": str(error)[:1000]}
    print(
        json.dumps(
            {
                "base": args.base,
                "head": args.head,
                "image": args.image,
                "receipt": receipt,
            },
            sort_keys=True,
        )
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
