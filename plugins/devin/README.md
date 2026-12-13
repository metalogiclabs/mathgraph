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

## Task checks

A maintainer can enrol a task with existing behaviour to preserve and missing behaviour to achieve. Ordinary adoption still requires every baseline check to pass. Use a fresh local state directory for each task. Task history stays local. The shared service accepts only passing baselines.

From the checkout, use the installed interpreter to run the offline calibration.

```sh
"$MATHGRAPH_DEVIN_PYTHON" examples/devin_task.py
```

This creates a disposable route table, exercises the actual plugin command using simulated events, checks that withdrawing the repair restores the failure and verifies the restored solution. It requires no login. With the matching plugin installed, add `--live` to launch one interactive Devin calibration in a new directory. Trust only that directory. Review any requests and exit at the final answer so the script can audit the export. It leaves the files in place. The live path checks delivery and final replay without changing the agent's files afterward. These are calibration exercises, not comparisons of agent performance.

### Enrol a reviewed task

Keep the normal dependency manifest with one entry per check. Use the same executable checker contract for every claim. Outside the subject create a separate task file covering every declared claim ID. For the route-table example the manifest calls the two claims `local` and `remote`.

```json
{
  "version": 1,
  "objective": "Preserve local routing and add the remote route",
  "claims": {
    "local": {"role": "preserve", "prompts": [38, 80], "action": "Check the original local route."},
    "remote": {"role": "achieve", "prompts": [28, 77], "action": "Check the remote route."}
  }
}
```

```sh
assure_engine() { "$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook "$@"; }
assure_engine task-plan --task "$plan" --root "$subject" --repository "$repository" --revision "$revision" --path README.md
assure_engine adopt --task "$plan" --state "$MATHGRAPH_DEVIN_STATE" --root "$subject" --checker "$witness" --timeout 60
```

The optional plan reads selected Markdown, text, Python or Rust documents, inventories the 104 catalogue questions and shows the reviewed links. Use a full revision ID. Source hashes are measured, the revision is caller supplied. Candidate requirements require independent review. A linked question does not establish coverage.

Preservation must pass at enrollment. Achievement must produce a determinate mismatch against its frozen expected value. An unavailable checker or changed expectation yields UNKNOWN. For task contracts each changed declared snapshot replays all checks, including those initially failing. Targeted `fix --claim` still just rechecks a claim. It cannot certify the task. A complete pass means READY_FOR_REVIEW for the checks only. Keep the checker, inputs, referenced dependencies, interpreter and evidence under appropriate control. Local command hooks do not provide isolation.

For expensive witnesses export `MATHGRAPH_DEVIN_DEFER=1` before launching Devin. The existing background verifier returns PENDING and delivers a result on a subsequent matching event. Check `status --session SESSION_ID` or run a fresh `gate` if the session ends first. A deferred worker can outlive an editor session. Use a separate state directory per trial.

### Check a repair by withdrawing it

In a disposable copy, record four consecutive full `gate --state "$MATHGRAPH_DEVIN_STATE" --session sequence` replays on the enrolled original, candidate, exact original and exact candidate respectively. Expect exit codes 1, 0, 1, 0. Then run `withdrawal --state "$MATHGRAPH_DEVIN_STATE" --session sequence`. This read-only command checks history integrity, contract identity, current snapshot and exact repeated observations. It never resets a checkout. It establishes a repeatable difference on declared inputs. It cannot establish that omitted dependencies, hidden requirements or the full integration build are correct.

## Evidence and limits

The [native calibration record](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7539870559) covers plugin 0.1.0 at `55818bd`, MathGraph 0.1.0rc1, macOS, Devin CLI 3000.16.16 and SWE-2 Flash Medium. One seeded indexing defect produced FAIL, PASS, UNKNOWN and PASS, followed by an independent PASS. The model had already seen correct code.

To exercise the packaged command after installation, run this from the MathGraph root.

```sh
"$MATHGRAPH_DEVIN_PYTHON" -m unittest discover -s tests -p test_devin_plugin.py -v
```

This test simulates host events. A different client or managed cloud installation needs its own native calibration. Comparative benefit remains unknown pending [matched sessions and held-out scoring](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7545431876).

## Reviewed change scope in 0.3.0

Use a fresh environment and state for an upgrade. Keep the prior checkout and state for replay. The existing shell hook calls the configured engine. Verify its version and path before switching. Unset both environment variables to deactivate. Use the Devin plugin manager to remove the local registration. Keep receipts outside the project.

For a finite task with exactly one claim of each role, add `--scope /absolute/operator/scope.json` to the task adoption command in place of `--casebook`. Example for claim IDs retain and extend:

```json
{"version":1,"authority":"Approved two-flag exception, revision 3",
 "domain":{"bits":2},"baseline":{"00":0,"01":0,"10":0,"11":0},
 "changes":{"11":1},
 "context":{"retain":"The legacy reader requires both flags.","extend":"Both flags enable the new path."}}
```

The maintainer supplies every baseline result, the allowed changes and their target values. Identify a real reviewed source. Resolve competing interpretations before adoption. No inference grants authority. For arbitrary inputs, replace the domain with a cases object mapping IDs to distinct JSON inputs. Baseline keys must match exactly. Up to 14 bits or 16384 named cases. This checks equality over the declared inputs only.

The normal checker contract still applies. For the second invocation with CLAIM --observe-cases, read {"inputs":{"id":value}} on stdin and return {"observed":{"id":result}} for exactly those IDs. Observe actual behaviour without consulting the expected answers. Both regions must reproduce the reviewed baseline before enrollment. List every consequential input in the manifest. Keep the scoped file, checker and plan outside the project under operator control.

Read the shortest reported failing input, reviewed context, changed dependencies and preceding verdict changes. Recheck after a repair. A withdrawn PASS requires fresh evidence. Use a complete independent replay before acceptance. The hook cannot enforce completion, prove the scope matches intent or isolate an operator from an editor with the same account.

## Explore missing cases in 0.4.0

Use the existing adoption command with an additional external file, for example
`--discover /absolute/operator/probes.json`. Start with a disposable worktree.
Use the installed 0.4 engine checkout and check `adopt --help` before enrollment.
The plugin's shell command is unchanged. No service or remote model is needed for probing.

```json
{"version":1,"claim":"public","domain":{"subsets":"ABC"},"anchors":{"A":1,"B":1,"C":1,"AB":2}}
```

Choose an existing claim with a trusted batch observer. It receives the same
`--observe-cases` request as a casebook, with string IDs and input strings.
Use a pure, inexpensive observer. It must support every generated input.
Choose 2–10 distinct, sorted ASCII letters. Each letter must have a public
example. The observer receives all subsets as sorted strings, including the
empty string. The engine tries sum, maximum, bitwise OR and XOR on nonnegative
integers (empty result zero), or union on sorted character sets. It reports
one shortest unexplained result or a question distinguishing fitted patterns.

For positive flags use e.g.
`{"version":1,"claim":"public","domain":{"bits":3},"anchors":{"111":"fast"}}`.
The engine records the baseline at each anchor and one-bit neighbour. It asks
when previously distinct inputs change to the same answer. An existing positive
subset example with the same transition lowers priority. Such cases remain
unassessed. Negated conditions can defeat this heuristic.

The controller pins the file and observations. Discovery runs on the first
matching tool call and new snapshots after enrolled checks pass. The limit
is 1,024 probes per batch. A malformed batch gives UNKNOWN. A candidate asks
a question and never changes the enrolled verdict or grants merge authority.
To enforce a confirmed finding, have a maintainer add a reviewed case and
enroll a fresh state. No match establishes completeness. Omit the option to
keep ordinary operation. The new skill text needs a local plugin upgrade,
but a previously registered identical shell hook can use the new interpreter.

For ordinary reviews without discovery, add `--initial-check` at enrollment
to run the public checks on the first matching event of each fresh session
even when the agent leaves the baseline unchanged. Repeated unchanged
events retain normal deduplication.

### Compare decisions across consumers

Use a version 2 plan with the same `adopt --discover FILE` and trusted
`--observe-cases` interface when two routes should produce the same decision.
For example, check the versions a dependency resolver would consider after
copying a requirement. Compare the selected versions rather than object equality.

```json
{
  "version": 2,
  "claim": "public",
  "consumer": "Which versions remain eligible after copying a requirement?",
  "pairs": {
    "inner override": [["original", ">=1", true], ["copy", ">=1", true]]
  }
}
```

The operator supplies the pairs and an observer that understands each input.
Declare both routes' dependencies in the manifest. The engine batches up to
1,024 unique JSON inputs and compares canonical JSON results, including types
and array order. Project out irrelevant differences in the observer. Each input
and observation must fit 512 characters in canonical form. Return a failed batch
when a path is unavailable. Avoid sentinel values that could compare equal.

After enrolled checks pass, the advisory reports disagreement counts and one
example with baseline and current outputs. New splits take priority, followed
by shorter input pairs and then name. A pre-existing disagreement can surface
before the first edit. The baseline supplies history, never an answer key.
Check the requirement to decide whether either result is wrong. A shared bug
can pass every comparison. Confirmed obligations belong in reviewed checks.

To replay [three historical fixes](../../examples/devin_consumers.py) from
the repository root with the current wheel installed and Python 3.12, run

```sh
"$MATHGRAPH_DEVIN_PYTHON" -I examples/devin_consumers.py /path/to/trusted/packaging
```

The local pypa/packaging clone must contain the three pinned commits and
their parents. The example executes that code in disposable directories.
It simulates post-tool events through the installed engine and shell hook.
See the [replay results and limits](../../docs/devin-consumer-replay.md).
