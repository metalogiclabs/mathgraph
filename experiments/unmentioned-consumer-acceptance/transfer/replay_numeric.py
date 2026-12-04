"""Replay a separately labelled, post-transfer extension after the frozen sample is scored."""

from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FROZEN = "1f72472f071d6c01a984452bc7b189a3ca896e8dfc7c92181a7156a7b67272e9"


def run(repo, out):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old = HERE.parent / "signature-transfer"
        assert sha256((old / "call_forms.py").read_bytes()).hexdigest() == FROZEN
        shutil.copytree(old, root / old.name)
        (root / "transfer").mkdir()
        shutil.copy2(HERE / "score.py", root / "transfer/score.py")
        subprocess.run(
            ["git", "apply", str(HERE / "finite-outputs.patch")], cwd=root, check=True
        )
        test = """from call_forms import observable, Unobservable
assert observable(-0.0) != observable(0.0)
assert observable(1) != observable(1.0)
for x in [0.1, 1.5, -0.0, 1.7976931348623157e308, 5e-324]:
    assert float.fromhex(observable(x)["float_hex"]).hex() == x.hex()
for x in [float("nan"), float("inf"), -float("inf")]:
    try:
        observable(x)
    except Unobservable:
        continue
    raise AssertionError(x)
"""
        subprocess.run(
            [sys.executable, "-B", "-c", test], cwd=root / old.name, check=True
        )
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(root / old.name)],
            check=True,
        )
        subprocess.run(
            [sys.executable, root / "transfer/score.py", repo, out], check=True
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
