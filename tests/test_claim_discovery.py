import json
from pathlib import Path
import subprocess
import sys

import pytest

from mathgraph_check.claim_discovery import discover, python_documents, rust_documents, text_documents


REVISION = "a" * 40


def test_rust_field_defaults_attributes_and_distinct_api_scopes():
    rows = list(rust_documents('''/// Defaults to every state.
#[builder(default)]
pub step: Option<Duration>,
/// Returns an error if the frames differ.
pub fn merge(&self) -> Result<Self, Error> {
}
/// Returns an error if the frames differ.
pub fn combine(&self) -> Result<Self, Error> {
}
'''))
    assert [row["symbol"] for row in rows] == ["step", "merge", "combine"]
    assert rows[0]["line_start"] == rows[0]["line_end"] == 1
    assert rows[1]["line_start"] == rows[1]["line_end"] == 4
    assert "frames differ" in rows[1]["text"]


def test_python_intake_keeps_scope_and_does_not_execute(tmp_path):
    marker = tmp_path / "executed"
    source = f'''raise RuntimeError("must never execute")
from pathlib import Path
Path({str(marker)!r}).write_text("bad")
class Client:
    def send(self):
        """Must preserve the request identifier."""
'''
    rows = list(python_documents(source))
    assert rows[0]["symbol"] == "Client.send"
    assert rows[0]["text"] == "Must preserve the request identifier."
    assert not marker.exists()


def test_markdown_code_and_heading_are_not_turned_into_claims():
    source = '''# Defaults

The exporter must retain user metadata.

```python
assert True
```

Empty selections need owner review.
'''
    rows = list(text_documents(source))
    assert len(rows) == 2
    assert rows[0]["symbol"] == "Defaults"
    assert rows[0]["line_start"] == rows[0]["line_end"] == 3
    assert "assert True" not in json.dumps(rows)


def test_candidates_never_auto_adopt_or_inherit_a_passing_claim(tmp_path):
    path = tmp_path / "spec.md"
    path.write_text("This software is proved correct.\n")
    report = discover(tmp_path, [path.name], repository="owner/repo", revision=REVISION,
                      adopted={"old": "This software is proved correct."})
    row = report["candidates"][0]
    assert row["status"] == "CANDIDATE"
    assert row["evidence_status"] == "UNASSESSED"
    assert row["review"]["decision"] == "PENDING"
    assert row["review"]["existing_evidence_links"] == []
    assert report["counts"]["accepted_new_claims"] == 0


def test_repeatable_identity_changes_when_source_bytes_change(tmp_path):
    path = tmp_path / "api.rs"
    path.write_text("/// Retain metadata.\npub fn save() {}\n")
    run = lambda: discover(tmp_path, [path.name], repository="owner/repo", revision=REVISION)
    first = run()
    assert run() == first
    path.write_text("/// Drop metadata.\npub fn save() {}\n")
    assert run()["candidates"][0]["id"] != first["candidates"][0]["id"]


def test_invalid_python_is_visible_unknown_not_empty_success(tmp_path):
    (tmp_path / "bad.py").write_text("def invalid(:\n")
    report = discover(tmp_path, ["bad.py"], repository="owner/repo", revision=REVISION)
    assert report["extraction_issues"] == [{"path": "bad.py", "status": "UNKNOWN", "reason": "SyntaxError"}]
    assert report["counts"]["source_errors"] == 1


def test_no_documentation_does_not_imply_no_obligations(tmp_path):
    (tmp_path / "api.py").write_text("def save(x): return x\n")
    report = discover(tmp_path, ["api.py"], repository="owner/repo", revision=REVISION)
    assert report["counts"]["documentation_candidates"] == 0
    assert report["status"] == "CANDIDATE"
    assert "completeness" in report["boundary"]


def test_normalized_paths_cannot_duplicate_the_candidate_count(tmp_path):
    (tmp_path / "spec.md").write_text("Must retain identity.\n")
    with pytest.raises(ValueError, match="same source"):
        discover(tmp_path, ["spec.md", "./spec.md"], repository="owner/repo", revision=REVISION)


def test_symlink_cannot_read_a_source_outside_the_selected_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("Must remain outside.\n")
    (root / "linked.md").symlink_to(outside)
    with pytest.raises(ValueError, match="inside"):
        discover(root, ["linked.md"], repository="owner/repo", revision=REVISION)


@pytest.mark.parametrize("paths", [[], ["same.md", "same.md"], ["../outside.md"]])
def test_rejects_ambiguous_or_outside_scope(tmp_path, paths):
    with pytest.raises(ValueError):
        discover(tmp_path, paths, repository="owner/repo", revision=REVISION)


def test_cli_keeps_a_preexisting_review_report(tmp_path):
    (tmp_path / "spec.md").write_text("The client must preserve request identity.\n")
    out = tmp_path / "report.json"
    out.write_text("retained review\n")
    result = subprocess.run([sys.executable, "-m", "mathgraph_check.claim_discovery",
                             "--root", str(tmp_path), "--path", "spec.md",
                             "--repository", "owner/repo", "--revision", REVISION,
                             "--out", str(out)], cwd=Path(__file__).parents[1], capture_output=True)
    assert result.returncode != 0
    assert out.read_text() == "retained review\n"
