"""Ensure native execution failures cannot be promoted into precision evidence."""
import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "audits/nyx104/precision_witness.py"
spec = importlib.util.spec_from_file_location("nyx_precision_witness", PATH)
witness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(witness)


def test_native_precision_classification_requires_the_exact_executed_roster():
    names = ["ordinary", "ric"]
    good = "test ordinary ... ok\ntest ric ... ok\ntest result: ok. 2 passed; 0 failed;"
    assert witness.classify(0, good, names) == "PASS"
    assert witness.classify(101, good, names) == "UNKNOWN"
    assert witness.classify(0, good, ["ordinary"]) == "UNKNOWN"
    assert witness.classify(0, good + "\ntest ordinary ... ok", names) == "UNKNOWN"
    assert witness.classify(0, "test result: ok. 0 passed; 0 failed;", names) == "UNKNOWN"
    assert witness.classify(101, "error: could not compile", names) == "UNKNOWN"


def test_native_failure_needs_consistent_summary_and_exit():
    text = "test ordinary ... FAILED\ntest ric ... ok\ntest result: FAILED. 1 passed; 1 failed;"
    assert witness.classify(101, text, ["ordinary", "ric"]) == "FAIL"
    assert witness.classify(0, text, ["ordinary", "ric"]) == "UNKNOWN"
    assert witness.classify(101, text.replace("1 failed", "0 failed"), ["ordinary", "ric"]) == "UNKNOWN"


def test_repair_covers_both_exporters_and_retains_original_frame_tests():
    root = PATH.parent
    patch = (root / "epoch_precision.patch").read_text()
    assert patch.count('-            utc_epoch.append_value(s.epoch().to_time_scale(TimeScale::UTC).to_isoformat());') == 2
    assert "parquet_frame_fidelity.rs" not in patch
    assert len(witness.GROUPS["frames"][1]) == 3
    assert len(witness.GROUPS["roundtrip"][1]) == 9
