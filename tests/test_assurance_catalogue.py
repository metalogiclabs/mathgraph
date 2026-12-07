import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from mathgraph_check import catalogue


def test_all_candidates_and_original_finite_mapping_are_preserved():
    report = catalogue.navigate()
    assert [row["id"] for row in report["items"]] == list(range(1, 105))
    assert all(row["lifecycle"] == "CANDIDATE_PROMPT" for row in report["items"])
    assert all(row["full_family_coverage"] == "UNESTABLISHED" for row in report["items"])
    assert report["counts"]["historical_profile_mapped_prompts"] == 17
    assert report["counts"]["historical_profile_unmapped_prompts"] == 87
    assert report["counts"]["historical_fixed_cases_per_arm"] == 54
    assert report["counts"]["fully_covered_families"] == 0
    assert report["items"][103]["title"] == "Assurance value"
    assert report["complete_failure_coverage"] is False


def test_input_coverage_example_does_not_become_a_family_detector():
    row = catalogue.navigate(101)["items"][0]
    assert not row["historical_profiles"]
    assert {e["id"] for e in row["examples"]} == {"nyx-input-sensitivity"}
    assert "3/4" in row["examples"][0]["result"]
    assert row["current_requalification"] == "NOT_RUN_BY_NAVIGATOR"
    assert row["lifecycle"] == "CANDIDATE_PROMPT"


def test_value_link_preserves_comparator_tie_and_unmeasured_cost():
    row = catalogue.navigate(104)["items"][0]
    assert row["examples"][0]["id"] == "ci-value-comparator"
    assert "TIE" in row["examples"][0]["result"]
    assert "unmeasured" in row["examples"][0]["boundary"]
    assert "SOURCE" in row["capabilities"][0]["availability"]


def test_unconnected_candidate_remains_visible_and_unassessed():
    report = catalogue.navigate(5)
    assert report["items"][0]["id"] == 5
    assert not any(report["items"][0][key] for key in ("historical_profiles", "capabilities", "examples"))
    assert report["deployment"] == "NOT_ASSESSED"
    assert report["permission"] == "NO_ACTION_AUTHORIZED"


@pytest.mark.parametrize("value", [0, 105, -1, True, "101"])
def test_invalid_prompt_identity_is_rejected(value):
    with pytest.raises(ValueError):
        catalogue.navigate(value)


@pytest.mark.parametrize("source", [
    {"commit": "main", "path": "test.py"},
    {"commit": "a" * 40, "path": "../test.py"},
    {"commit": "a" * 40, "path": "/test.py"},
])
def test_links_cannot_hide_moving_refs_or_escaping_paths(source):
    with pytest.raises(ValueError):
        catalogue.source_url(source)


def test_cli_json_markdown_and_no_overwrite(tmp_path):
    output = tmp_path / "catalogue.md"
    assert catalogue.main(["--prompt", "101", "--format", "markdown", "--out", str(output)]) == 0
    text = output.read_text()
    assert "Input coverage" in text and "3/4" in text
    assert "UNESTABLISHED" in text and "/blob/04ffb3" in text
    assert catalogue.main(["--out", str(output)]) == 2
    assert output.read_text() == text
    proc = subprocess.run([sys.executable, "-m", "mathgraph_check.codex_hook", "catalogue", "--prompt", "104"],
                          capture_output=True, text=True, check=True)
    assert json.loads(proc.stdout)["items"][0]["id"] == 104


def test_main_source_paths_and_workflow_definitions_exist():
    _, links = catalogue.load()
    root = Path(__file__).parents[1]
    for group in ("capabilities", "examples", "historical_profiles"):
        for record in links[group]:
            refs = record.get("sources", []) + record.get("workflows", []) + ([record["source"]] if "source" in record else [])
            for source in refs:
                if source["commit"] == links["inventory_commit"]:
                    assert (root / source["path"]).is_file(), source


@pytest.mark.skipif(os.environ.get("MATHGRAPH_CATALOGUE_GIT_AUDIT") != "1", reason="requires the explicitly fetched historical Git objects")
def test_every_historical_source_link_resolves_to_a_git_blob():
    _, links = catalogue.load()
    for group in ("capabilities", "examples", "historical_profiles"):
        for record in links[group]:
            refs = record.get("sources", []) + record.get("workflows", []) + ([record["source"]] if "source" in record else [])
            for source in refs:
                kind = subprocess.check_output(["git", "cat-file", "-t", source["commit"] + ":" + source["path"]], text=True).strip()
                assert kind == "blob", source
