import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("coverage_audit", Path(__file__).parents[1] / "examples/assurance_coverage_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.mark.parametrize("code,stdout,expected", [
    (0, "test sample ... ok\ntest result: ok. 1 passed; 0 failed;", "PASS"),
    (101, "test sample ... FAILED\ntest result: FAILED. 0 passed; 1 failed;", "FAIL"),
    (101, "error: linker clang not found", "UNKNOWN"),
    (0, "test result: ok. 0 passed; 0 failed;", "UNKNOWN"),
    (0, "test another ... ok\ntest result: ok. 1 passed; 0 failed;", "UNKNOWN"),
    (101, "test sample ... ok\ntest result: ok. 1 passed; 0 failed;", "UNKNOWN"),
    (0, "test sample ... ok\ntest result: ok. 1 passed; 0 failed;\ntest result: ok. 1 passed; 0 failed;", "UNKNOWN"),
])
def test_native_classification_is_conclusive_only_for_one_selected_test(code, stdout, expected):
    assert audit.verdict(code, stdout, "sample") == expected


def test_ci_aggregation_keeps_failure_and_uncertainty_distinct():
    assert audit.aggregate(["PASS", "UNKNOWN"]) == "UNKNOWN"
    assert audit.aggregate(["FAIL", "UNKNOWN"]) == "FAIL"
    assert audit.aggregate(["PASS", "PASS"]) == "PASS"
    assert audit.aggregate([]) == "UNKNOWN"
