"""Replay a fixed first-parent history and verify both caller operations at every revision."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

BASE = "da37f9de442b69fbcaa9f54fb042c2a6999473a6"
FIRST_FAIL = "f9cdcb990dbb87a9748e61a9a28c2ad737e60452"
RESTORED = "f42daddf205f335fea6e200dad46049f33e71221"
TIP = "b891e1ff2f13d33dad577a6c99f17044712e6db3"
PROBE = Path(__file__).with_name("probe.py")


def verify(rows):
    if len(rows) != 52 or [rows[i]["sha"] for i in (0, 1, 42, 51)] != [BASE, FIRST_FAIL, RESTORED, TIP]:
        raise ValueError("revision history changed")
    for i, row in enumerate(rows):
        failed = 1 <= i < 42
        expected = {"equality": "OverflowError" if failed else True,
                    "lookup": "OverflowError" if failed else "found",
                    "builtin_control": "found", "small_control": "found"}
        if json.dumps(row["observed"], sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"unexpected caller observation at {row['sha']}")


def replay(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args])

    revisions = [BASE, *git("rev-list", "--reverse", "--first-parent", f"{BASE}..{TIP}").decode().splitlines()]
    rows = []
    for sha in revisions:
        with tempfile.TemporaryDirectory() as directory:
            archive = io.BytesIO(git("archive", sha, "more_itertools"))
            with tarfile.open(fileobj=archive) as tree:
                tree.extractall(directory, filter="data")
            probe = Path(directory) / "probe.py"
            probe.write_bytes(PROBE.read_bytes())
            raw = subprocess.check_output([sys.executable, "-E", "-s", "-S", str(probe)], cwd=directory)
            rows.append({"sha": sha, "observed": json.loads(raw)})
    verify(rows)
    return {"repository": "more-itertools/more-itertools", "rows": rows,
            "probe_sha256": hashlib.sha256(PROBE.read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(replay(sys.argv[1]), sort_keys=True, indent=2))
