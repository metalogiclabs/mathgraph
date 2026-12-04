"""Check native gate outcomes and verify that selection follows the edited function signature."""

import json
import sys
from pathlib import Path

from assemble import assemble
from gates import evaluate, install, read_json


def run(lab, core, root, out):
    assemble(lab, core, root)
    install(root)
    results = {}
    for arm in ("ordinary", "apatch", "mathgraph"):
        for equal in (False, True):
            initial, native = evaluate(root, arm, equal)
            results[arm + ("-equal" if equal else "-enrolled")] = {
                "delivered": initial,
                "native": native,
            }
    records = results["mathgraph-enrolled"]["delivered"]["observations"]
    assert list(records) == ["application.read_series"]
    sample = records["application.read_series"]
    assert [r[1] for r in sample["expected"]["rows"][1]] == [1002, 1005] and sample[
        "actual"
    ]["rows"][1] == []
    source = root / "application.py"
    original = source.read_text()
    source.write_text(original.replace("def read_series(", "def replay_files("))
    assert list(read_json([sys.executable, "discover.py"], root)) == [
        "application.replay_files"
    ]
    manifest = root / "changed-modules.json"
    moved = root / "another_file.py"
    source.rename(moved)
    manifest.write_text(json.dumps([moved.name]))
    assert list(read_json([sys.executable, "discover.py"], root)) == [
        "another_file.replay_files"
    ]
    moved.rename(source)
    manifest.write_text(json.dumps([source.name]))
    source.write_text(
        original.replace(
            "def read_series(recordings: Sequence[Path]", "def read_series(recordings"
        )
    )
    assert read_json([sys.executable, "discover.py"], root) == {}
    source.write_text(
        original.replace(
            "    rows = []",
            "    if options.duration is not None:\n        return [[] for _ in recordings]\n    rows = []",
        )
    )
    noop = read_json([sys.executable, "discover.py"], root)["application.read_series"]
    assert (
        noop["expected"]["rows"] != noop["actual"]["rows"]
        and noop["expected"]["options"] == noop["actual"]["options"]
    )
    source.write_text(original)
    assert all(
        results[k]["delivered"]["observations"] == records
        for k in ("apatch-equal", "ordinary-equal")
    )
    assert results["ordinary-equal"]["native"]["exit"] == 1
    assert (
        results["apatch-enrolled"]["native"]["contract_holds"]
        and not results["apatch-equal"]["native"]["contract_holds"]
    )
    results["selector_controls"] = {
        "renamed_function": True,
        "renamed_module": True,
        "missing_signature_selected": False,
        "always_empty_output_detected": True,
    }
    out.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
