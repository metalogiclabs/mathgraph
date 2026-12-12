# MathGraph Assurance for Devin CLI

After an edit, Devin can see which adopted behavior failed and what the witness observed. A maintainer chooses the claim and witness before editing. The plugin provides feedback only. It leaves permissions and merge policy unchanged.

## Install locally

Use a reviewed MathGraph checkout, Python 3.10+ on Linux or macOS, and a disposable subject project for calibration. Start at the MathGraph repository root, outside the subject. Use a fresh virtual environment and a private state directory per project. Replace the example paths below.

```sh
repo="$(pwd -P)"
subject=/absolute/path/to/subject
witness=/absolute/path/to/reviewed-witness
export MATHGRAPH_DEVIN_STATE="$HOME/.local/state/mathgraph/subject"
export MATHGRAPH_DEVIN_PYTHON="$HOME/.venvs/mathgraph-devin/bin/python"
python3 -m venv "$HOME/.venvs/mathgraph-devin"
"$MATHGRAPH_DEVIN_PYTHON" -m pip install "$repo"
"$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook --help
devin plugins install --local "$repo/plugins/devin"
```

Stop if any command fails. The isolated Python check must work without the user site or PYTHONPATH. Install once. Keep both exports in the shell that launches Devin. Avoid a second registration via the project-local hook.

## Enroll and verify

Review the [claim manifest and witness contract](../../docs/codex-edit-assurance.md#declare-and-adopt-a-claim) in a known passing checkout. Keep the executable witness and state outside the subject. Adopt once before the first edit.

```sh
assure() { "$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook "$@" --state "$MATHGRAPH_DEVIN_STATE"; }
assure adopt --root "$subject" --checker "$witness" --timeout 10
```

After successful adoption, run `cd "$subject" && devin`. Check `/hooks` for a single MathGraph post-tool hook and invoke `/mathgraph-assurance:assurance`. With no state variable the hook stays silent. A missing configured engine or withdrawn checker should yield UNKNOWN. Silence alone provides no evidence. Keep total witness time well within the 120-second hook limit.

For calibration, break the adopted behavior in the disposable project and confirm Devin sees FAIL before its next edit. Restore it and expect PASS. Temporarily move the witness aside, make a harmless edit and expect UNKNOWN. Restore the same witness and undo the harmless edit. Expect PASS without re-adopting.

After the session, use the same shell to audit the actual session ID and force a fresh replay under a distinct ID.

```sh
assure audit --session REPLACE_WITH_DEVIN_SESSION_ID
assure check --session final-review
assure audit --session final-review
```

VERIFIED means the stored history is internally consistent. Inspect the replay results for PASS on every required claim. For protected decisions, verify the exact final revision under separate control. An agent able to replace the interpreter, witness or history can undermine local evidence.

## Evidence and limits

The [native calibration record](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7539870559) covers plugin 0.1.0 at `55818bd`, MathGraph 0.1.0rc1, macOS, Devin CLI 3000.16.16 and SWE-2 Flash Medium. One seeded indexing defect produced FAIL, PASS, UNKNOWN and PASS, followed by an independent PASS. The model had already seen correct code.

To exercise the packaged command after installation, run this from the MathGraph root.

```sh
"$MATHGRAPH_DEVIN_PYTHON" -m unittest discover -s tests -p test_devin_plugin.py -v
```

This test simulates host events. A different client or managed cloud installation needs its own native calibration. Comparative benefit remains unknown pending [matched sessions and held-out scoring](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7545431876).
