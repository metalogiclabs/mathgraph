"""Oracle checks, not substitutes for executing the external Rust library."""
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("aerospace_witness", Path(__file__).parents[1] / "examples/aerospace_change/witness.py")
witness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(witness)
CONTRACT = {"fixtures": [{"id": "one"}], "tolerance_absolute": 1e-10}


def observation(matrix):
    return {"variant": "XZ", "matrices": [{"id": "one", "matrix": matrix}]}


def test_orthogonality_alone_does_not_establish_proper_rotation():
    result = witness.assess(observation([[1, 0, 0], [0, -1, 0], [0, 0, 1]]), CONTRACT, "XZ")
    assert result["diagnostics"][0]["orthonormal"]
    assert not result["diagnostics"][0]["right_handed"]
    assert result["expected"] != result["observed"]


def test_proper_rotation_passes_scalar_oracle():
    result = witness.assess(observation([[0, -1, 0], [1, 0, 0], [0, 0, 1]]), CONTRACT, "XZ")
    assert result["expected"] == result["observed"]


def test_changed_observation_retains_the_adopted_case_identity():
    reflected = witness.assess(observation([[1, 0, 0], [0, -1, 0], [0, 0, 1]]), CONTRACT, "XZ")
    rotated = witness.assess(observation([[1, 0, 0], [0, 1, 0], [0, 0, 1]]), CONTRACT, "XZ")
    assert reflected["case"] == rotated["case"]
    assert reflected["expected"] == rotated["expected"]
    assert reflected["observed"] != rotated["observed"]


@pytest.mark.parametrize("document", [
    {"variant": "XZ", "matrices": []},
    {"variant": "XY", "matrices": []},
    {"variant": "XZ", "matrices": [{"id": "one", "error": "native failed"}]},
    observation([[1, 0, 0], [0, float("nan"), 0], [0, 0, 1]]),
    observation([[1, 0], [0, 1]]),
])
def test_incomplete_or_invalid_execution_is_not_a_behavioral_verdict(document):
    with pytest.raises(ValueError):
        witness.assess(document, CONTRACT, "XZ")
