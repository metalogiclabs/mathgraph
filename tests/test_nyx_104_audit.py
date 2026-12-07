"""Guard complete accounting and distinguish observations from missing execution."""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "audits/nyx104" / filename)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


audit = module("nyx104_audit", "audit.py")
native = module("nyx104_native", "native.py")


def output(failed=(), omitted=()):
    lines = [f"test {name} ... {'FAILED' if name in failed else 'ok'}" for name in native.CASES if name not in omitted]
    n = len(native.CASES) - len(omitted)
    lines.append(f"test result: {'FAILED' if failed else 'ok'}. {n-len(failed)} passed; {len(failed)} failed;")
    return "\n".join(lines)


def test_one_failed_case_is_retained_with_the_other_eight_observations():
    status, complete, actual = native.summarize(101, output(failed={"fractional_utc_epoch"}))
    assert status == "FAIL" and complete
    assert len(actual) == 9
    assert sum(outcome == "ok" for _, outcome in actual) == 8


@pytest.mark.parametrize("code,text", [
    (101, "error: compile failed"),
    (0, output(omitted={"fractional_utc_epoch"})),
    (0, output() + "\ntest fractional_utc_epoch ... ok"),
    (0, output().replace("9 passed; 0 failed;", "0 passed; 0 failed;")),
    (101, output()),
])
def test_missing_or_inconsistent_execution_stays_unknown(code, text):
    assert native.summarize(code, text)[0] == "UNKNOWN"


def test_annotation_review_preserves_all_prompt_ids_and_open_residuals():
    path = ROOT / "audits/nyx104/annotations.tsv"
    rows = list(csv.DictReader(path.open(), delimiter="\t"))
    assert [int(r["id"]) for r in rows] == list(range(1, 105))
    assert all(r["assessment"] in audit.STATUSES for r in rows)
    assert all(r["unassessed_residual"] and r["next_check"] for r in rows)
    assert all(r["assessment"] == "UNASSESSED" or r["evidence"] for r in rows)
    # A shared observation across several prompts is not several independent defects.
    assert {int(r["id"]) for r in rows if r["assessment"] == "COVERAGE_GAP"} == {66, 73, 77, 101}


def test_no_whole_family_pass_status_is_available():
    assert "PASS" not in audit.STATUSES
    assert "FULLY_COVERED" not in audit.STATUSES


def test_consistent_but_unexecuted_receipt_cannot_qualify_the_native_job(tmp_path):
    (tmp_path / "stdout.txt").write_text("error: compiler unavailable")
    (tmp_path / "result.json").write_text(json.dumps({"status": "UNKNOWN", "complete": False,
        "returncode": 101, "upstream": native.demo.FIXED, "cases": []}))
    with pytest.raises(ValueError, match="complete executed case roster"):
        native.verify_artifacts(tmp_path)
