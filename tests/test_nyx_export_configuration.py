import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


spec = importlib.util.spec_from_file_location(
    "nyx_export_configuration", Path(__file__).parents[1] / "examples/nyx_export_configuration.py")
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)

BODY = '''    pub fn to_parquet<P: AsRef<Path>>(
        let path_buf = cfg.actual_path(path);
        let states = if cfg.start_epoch.is_some() || cfg.end_epoch.is_some() || cfg.step.is_some() {
            interpolate()
        } else {
            self.states.to_vec()
        };
        Some(fields) => fields,
        metadata.insert(k, v);
    }
'''
OTHER = '''    /// Allows resampling
    pub fn other_exporter() {
        let path_buf = cfg.actual_path(path);
        Some(fields) => fields,
        metadata.insert(k, v);
    }
'''


def test_seeded_changes_leave_other_exporters_and_untargeted_options_intact():
    source = BODY + OTHER
    rows = panel.seeded_changes(source)
    assert set(rows) == {"fields", "metadata", "timestamp"}
    assert all(code.endswith(OTHER) for code in rows.values())
    assert "Some(fields) => fields," in rows["metadata"].split(OTHER)[0]
    assert "metadata.insert(k, v);" in rows["fields"].split(OTHER)[0]
    assert "let path_buf = cfg.actual_path(path);" in rows["fields"].split(OTHER)[0]


def test_proposed_repair_preserves_explicit_step_route_and_other_exporters():
    code = panel.proposed_sampling_repair(BODY + OTHER)
    assert "if cfg.step.is_some() {\n            interpolate()" in code
    assert "state.epoch() >= epoch" in code
    assert "state.epoch() <= epoch" in code
    assert code.endswith(OTHER)


def test_ambiguous_source_does_not_silently_apply_a_mutation():
    ambiguous = BODY.replace("metadata.insert(k, v);", "metadata.insert(k, v); metadata.insert(k, v);")
    with pytest.raises(ValueError, match="exactly once"):
        panel.seeded_changes(ambiguous + OTHER)


def test_frozen_contract_keeps_four_new_proposals_separate_from_original_controls():
    assert panel.CONTRACT["status"] == "AUTHOR_PROPOSED_NOT_OWNER_RATIFIED"
    assert set(panel.CONTRACT["claims"]) == {"fields", "metadata", "timestamp", "range_without_step"}
    assert len(panel.NAMES) == 7
    assert all(name.startswith("original::") for name in panel.ORIGINAL.values())
    assert "owner agreement" in panel.CONTRACT["claims"]["range_without_step"]["interpretation_boundary"]


@pytest.mark.parametrize("code,stdout,expected", [
    (0, "test proposed ... ok\ntest result: ok. 1 passed; 0 failed;", "PASS"),
    (101, "test proposed ... FAILED\ntest result: FAILED. 0 passed; 1 failed;", "FAIL"),
    (101, "error: could not compile", "UNKNOWN"),
    (0, "test result: ok. 0 passed; 0 failed;", "UNKNOWN"),
])
def test_native_collector_retains_process_evidence_and_locked_inputs(tmp_path, monkeypatch, code, stdout, expected):
    root, output = tmp_path / "source", tmp_path / "evidence"
    root.mkdir()
    (output / "native-logs").mkdir(parents=True)
    for relative in (panel.demo.EXPORTER, panel.demo.TEST, panel.demo.COMPAT, panel.FIXTURE,
                     ".mathgraph/native/Cargo.toml", ".mathgraph/native/Cargo.lock"):
        p = root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("pinned input")
    monkeypatch.setattr(panel.demo, "git", lambda *args: "a" * 40)
    def run(command, **kwargs):
        assert "--locked" in command
        assert kwargs["cwd"] == output
        return SimpleNamespace(returncode=code, stdout=stdout, stderr="compiler diagnostic")
    monkeypatch.setattr(panel.subprocess, "run", run)
    assert panel.invoke(root, output, "baseline", "claim", "proposed") == expected
    receipt = json.loads((output / "native-logs/baseline-claim.json").read_text())
    assert receipt["source_commit"] == "a" * 40
    assert len(receipt["inputs_sha256"]) == 6
    assert receipt["stdout"] == stdout
    assert receipt["status"] == expected
