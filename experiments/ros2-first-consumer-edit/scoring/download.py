"""Download the exact archived editor receipts and verify their published ZIP digests."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile


def collect(destination):
    destination.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(__file__).with_name("receipts.json").read_text())
    assert set(manifest) == {"repository","run","head","artifacts"}
    repo = manifest["repository"]
    run = json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/actions/runs/{manifest['run']}"]))
    assert run["head_sha"] == manifest["head"] and run["conclusion"] == "success"
    for artifact in manifest["artifacts"]:
        path = f"repos/{repo}/actions/artifacts/{artifact['id']}"
        meta = json.loads(subprocess.check_output(["gh","api",path]))
        assert meta["name"] == artifact["name"] and meta["workflow_run"]["id"] == manifest["run"]
        raw = subprocess.check_output(["gh","api",path+"/zip"])
        assert "sha256:"+hashlib.sha256(raw).hexdigest() == meta["digest"] == artifact["digest"]
        arm = artifact["name"].removeprefix("ros-first-edit-")
        assert arm in {"ordinary","apatch","mathgraph"}
        name = "first-edit-"+arm+".json"
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            assert archive.namelist() == [name] and archive.testzip() is None
            (destination/name).write_bytes(archive.read(name))


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
