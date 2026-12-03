"""Exercise the PR gate on three Git commits using real Docker in CI."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from codex_native_roundtrip import hooked_project

IMAGE = "python@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89"
ACTION = (
    Path(__file__).resolve().parents[1]
    / ".github/actions/adopted-behavior-gate/gate.py"
)


def run():
    with tempfile.TemporaryDirectory() as temp:
        parent = Path(temp)
        root = parent / "project"
        checker = parent / "host-witness"
        hooked_project(root, parent / "state", checker, casebook=True)
        witness = root / "witness"
        witness.write_text(
            checker.read_text().replace(
                "#!" + sys.executable, "#!/usr/local/bin/python3"
            )
        )
        witness.chmod(0o755)

        def commit(label):
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "add",
                    ".mathgraph",
                    "position.txt",
                    "witness",
                ],
                check=True,
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    label,
                ],
                check=True,
            )
            return subprocess.check_output(
                ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
            ).strip()

        base = commit("adopt")
        (root / "position.txt").write_text("west\n")
        failing = commit("change position")
        (root / "position.txt").write_text("east\n")
        passing = commit("restore position")
        book = root / ".mathgraph/cases.json"
        original_book = book.read_bytes()
        book.write_bytes(original_book + b"\n")
        changed_book = commit("edit frozen cases")
        book.write_bytes(original_book)
        witness.write_text("#!/bin/sh\nprintf 'candidate witness ran'\nexit 0\n")
        replaced = commit("replace witness")
        cases = {}
        for name, head, expected in [
            ("fail", failing, 1),
            ("repair", passing, 0),
            ("witness-change", replaced, 2),
            ("casebook-change", changed_book, 2),
        ]:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(ACTION),
                    "--repo",
                    str(root),
                    "--base",
                    base,
                    "--head",
                    head,
                    "--checker",
                    "witness",
                    "--casebook",
                    ".mathgraph/cases.json",
                    "--image",
                    IMAGE,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            data = json.loads(proc.stdout)
            assert proc.returncode == expected, (
                name,
                proc.returncode,
                proc.stdout,
                proc.stderr,
            )
            assert data["base"] == base and data["head"] == head
            cases[name] = data
        result = cases["fail"]["receipt"]["results"]["second"]
        assert result["checker_status"] == "PASS"
        assert result["casebook"]["failures"]["second-label"]["observed"] == "west"
        assert cases["casebook-change"]["receipt"]["status"] == "UNKNOWN"
        assert cases["repair"]["receipt"]["results"]["second"]["status"] == "PASS"
        assert cases["witness-change"]["receipt"]["status"] == "UNKNOWN"
        return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    data = run()
    args.receipt.write_text(json.dumps(data, indent=2) + "\n")
    print("PR gate: behavioral failure blocked; repair passed; changed witness blocked")
