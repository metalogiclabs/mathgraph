# Check adopted behavior between agent edits

A project can adopt a behavior once and give its coding agent fresh evidence when an edit affects that behavior. The hook runs after a matching tool completes. For each failed or indeterminate check it presents the adopted claim text before the observations. State conventions such as index origin, physical units and rounding explicitly when they determine the correct behavior. It can report a failing claim, the witness inputs, expected and observed values, changed files, and remaining sources of evidence before the agent chooses its next edit.

## Install

For the [native Devin CLI plugin](../plugins/devin/README.md), follow its local installation and replay instructions. Choose one registration method per project.

Use a dedicated Python 3.10+ environment on Linux or macOS. The project supplies a `.mathgraph/claim-dependencies.json` manifest and an executable witness. Keep the state directory outside the checkout and use one directory per project.

```sh
python -m pip install /path/to/mathgraph
mathgraph-assure adopt --root /path/to/project --state /path/to/state \
  --checker /path/to/trusted-witness
mathgraph-assure install --agent codex --state /path/to/state
```

| Agent | Project configuration | Matching completed tools |
| --- | --- | --- |
| Codex | `.codex/hooks.json` | `apply_patch`, `Bash` |
| Claude Code | `.claude/settings.local.json` | `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `Bash` |
| Devin CLI | `.devin/hooks.v1.json` | `exec`, `edit`, `write`, `apply_patch`, `notebook_edit`, `write_to_process`, `get_output` |

Use the corresponding `--agent` value (`codex`, `claude`, or `devin`) and review the generated command through the client’s normal project-trust process. Repeating installation with identical arguments retains one registration. Existing unrelated hooks are preserved. The generated interpreter and state paths are machine-specific. `python -m mathgraph_check.codex_hook` provides the same commands. [Codex](https://developers.openai.com/codex/hooks) · [Claude Code](https://code.claude.com/docs/en/hooks) · [Devin CLI](https://docs.devin.ai/cli/extensibility/hooks/overview)

## Declare and adopt a claim

For example, a sequence claim could depend on a Python binding and a compiled library.

```json
{"version":1,"claims":{"second":"Index one returns the second item"},
 "routes":[{"conclusion":"second","inputs":["binding.py","libsubject.so"]}]}
```

All inputs and premise claims on one route jointly support its conclusion. Each route for the same conclusion must independently suffice. Include the source, build receipt, binary, checker dependencies and runtime configuration that the conclusion relies on. The witness must rebuild or select the artifact corresponding to the candidate source when native code changes.

A route can also name a source directory with a trailing slash, for example `"inputs": ["src/", "lean-toolchain"]`. During editing, MathGraph inventories regular files under that directory, including untracked files. If an implementation moves into a new file there, subsequent edits to its contents, name or file mode can trigger the same claim. Receipts list changed member paths relative to the adopted snapshot. The Git comparison uses the committed subtree on each revision. Declare additional directories or files for dependencies elsewhere.

Choose a source directory whose contents are stable while the checker runs. The local inventory includes generated and ignored files within the selected directory. A missing or unreadable directory, symbolic link, nested Git repository or special file leaves claims with no other complete route UNKNOWN. Keep build output outside the selected source directory. The optional source-excerpt argument takes an individually declared regular file. Existing enrollments keep their original scope until a revised manifest is adopted.

### Following a selected Python module

A version 2 manifest can enroll the file selected by an ordered search for a top-level Python module. Declare the consumer and any configuration that sets the search order as ordinary inputs. Each proposal still uses the search order adopted at the base.

```json
{
  "version": 2,
  "claims": {"distance": "The default distance remains 42."},
  "routes": [{"conclusion": "distance", "inputs": ["consumer.py", "base/units.py"]}],
  "python_imports": {"base/units.py": {"module": "units", "roots": ["overrides", "base"]}}
}
```

At adoption `base/units.py` must be the selected file. If `overrides/units.py` later appears, MathGraph records the newly selected path and checks its contents. Removing it can restore the original selection. The editor also checks the selected file’s mode and content hash. Changes to an unselected file alone leave the selection intact. The checker must run under the declared search order. This adapter covers ordinary top-level CPython source modules in repository directories. Packages, binary and bytecode winners, missing selections and unsupported search locations yield `UNKNOWN` when the claim loses its last usable route. Use directory inputs for other loaders and dependency types. Pull-request impact analysis conservatively rechecks changes within either search root, including unimported neighbors.

### Returning a pending decision during long checks

```sh
mathgraph-assure install --state "$STATE" --agent codex --defer --require-pass
mathgraph-assure status --state "$STATE" --session "$SESSION_ID"
```

The post-edit handler returns `PENDING` with the adopted claim set, a digest of its declared inputs and a session request number. A background worker replays the enrolled claims. During a check, a later edit can submit a newer request. The worker finishes its current run and checks the latest request, skipping intermediate requests. The status command reads the current snapshot immediately, and a subsequent callback on the same inputs can deliver the finished verdict once. A status query for an edit that the hook has not received returns `UNKNOWN`. If a worker exits early, the next callback can retry. The host must allow a child process to continue after the hook exits.

The installed completion gate with `--require-pass` independently verifies the current worktree before permitting completion. The witness budget set at adoption still applies in deferred mode. A witness that exceeds that budget yields `UNKNOWN`. Changed inputs are detected by comparing declared-input snapshots at measurement boundaries. A completed background result is available through `status` even when the editor sends no further event.


The checker receives the claim ID and runs in the project root. It prints one UTF-8 JSON object with unique keys and finite numbers, for example `{"case":{"sequence":["west","east"],"index":1},"expected":"east","observed":"west"}`. Exit zero for an exact JSON match and one for a mismatch. The optional `case` identifies the inputs used by the witness. Adoption requires a passing execution for every claim. It pins the expected value and any case. Later substitutions, inconsistent exits, malformed output, checker or declaration changes, timeouts, and inputs changing across verification produce `UNKNOWN`. For an unreadable verdict, the last 600 characters of the checker's error output can reach the editor. Review intended changes to the contract before re-adoption.

Use `--explain-input binding.py` at adoption to include excerpts of that declared source in failure feedback. This stores its passing UTF-8 text (up to 128 KiB per file) in local state and can send excerpts to the editing model. The diff shows where the checked snapshots differ. Fresh replay determines whether a proposed repair works.

## Discover calls from a Python reference

On a trusted reference checkout, select a public Python function with examples in its docstring. Discovery runs old valid calls in a separate Python process and writes a self-contained executable witness. The candidate and its tests take no part in choosing the calls.

```sh
mathgraph-assure discover --root /path/to/reference --source-root src \
  --function package.module:public_function --claim public-calls \
  --out /path/to/new-witness
(cd /path/to/candidate && /path/to/new-witness)
```

Run the witness from each project root. It returns 0 on a match, 1 on an observed difference, and 2 on an unreadable result. The output includes the arguments, expected observations and candidate observations. Review whether each difference violates the intended public contract. An intentional correction can also change a return value.

For a project with an older runtime, use `--python /path/to/subject/python` during discovery and run the generated witness with that Python at replay. The executable uses `python3` on the replay environment's PATH. The output path must be new. The command never replaces a previously reviewed witness.

To use the witness with the editor hooks or CI, add the same claim ID and its actual dependencies to the project's manifest and adopt the executable against the passing reference. For individually named failures in feedback, save `/path/to/new-witness --casebook` to a casebook file and pass it to `adopt --casebook`.

The generator uses literal examples, positional-to-keyword calls and valid omissions of trailing arguments. It retains up to 32 cases, each observed twice, from at most 64 distinct inputs. Values include finite floats, ordered string-keyed dictionaries, lists, tuples and iterators of at most 100 items, subject to a 1,024-value observation bound. A reference with no supported repeatable call returns UNKNOWN. The witness observes returns, exceptions and iterator contents for the named function. Callbacks, side effects, object identity and automatic selection of downstream callers require separate evidence.

## Keep independent examples with the claim

A witness checking three positions can pass even when the fourth is wrong. A casebook lets the maintainer record additional inputs and expected outputs under stable names. Derive the answers from the public contract, a trusted reference, or independently reviewed examples. For sequence indexing, enumerate every valid public position for each selected sequence length.

```json
{"version":1,"claims":{"position":{
  "fourth-of-four":{"input":{"labels":["west","east","south","north"],"position":4},"expected":"north"}
}}}
```

Declare the claim ID `position` with its one-based indexing contract and dependencies in the project manifest. Supply `--casebook .mathgraph/cases.json` to `adopt`. Relative paths resolve from the project root. Claims omitted from the file keep their ordinary witness. For each included claim, MathGraph also invokes `CHECKER CLAIM --observe-cases` in the project root. It writes a JSON object to standard input and reads the observed values from standard output. For the example above the request and a failing response are

```json
{"inputs":{"fourth-of-four":{"labels":["west","east","south","north"],"position":4}}}
{"observed":{"fourth-of-four":"south"}}
```

Return exit zero after successfully observing every requested ID, including observations that differ from the expected behavior. MathGraph compares the values itself, records every mismatch and puts the first counterexample, its input and the failure count in the agent's feedback. Missing or extra IDs, duplicate JSON keys, timeouts and observer errors yield an indeterminate observation. If one observer finds a mismatch and another returns incomplete evidence, the receipt retains the mismatch. The gate exits 2 and the monitor retries until both observations are determinate. A changed casebook requires re-adoption. The receipt distinguishes the ordinary checker's verdict from the casebook verdict. A clean replay establishes coverage of those specific cases. Add the observer's dependencies to the claim's declared routes.

The adopted-behavior GitHub Action accepts the same file as its optional `casebook` input. It adopts the examples from the base revision and checks their identity on the candidate.

### Try it with the L4YAML binding

Run these commands in a built Linux L4YAML checkout with `ffi/out/libl4yaml.so`. The example manifest declares the Python binding and that binary as the inputs to the claim. If a manifest already exists, add the example claim and its route to it. Set `WITNESS` to the absolute path of MathGraph's [ready-to-run lookup witness](../examples/l4yaml_key_casebook.py) and `STATE` to a directory outside the checkout. Its ordinary test checks an ASCII key. Its 36 additional checks cover prefix, complete and absent keys, embedded NULs and non-ASCII text. Expected lookup values come from the generated key/value pairs.

```sh
mkdir -p .mathgraph
# For a new manifest. Preserve any existing project declarations.
(set -C; "$WITNESS" --emit-manifest > .mathgraph/claim-dependencies.json)
"$WITNESS" --emit-casebook > .mathgraph/key-cases.json
mathgraph-assure adopt --root . --state "$STATE" --checker "$WITNESS" \
  --casebook .mathgraph/key-cases.json --explain-input python/l4yaml/types.py
mathgraph-assure install --agent codex --state "$STATE"
mathgraph-assure fix --state "$STATE" --claim key-identity
```

## Daily use

| Operation | Command following `mathgraph-assure` | Evidence |
| --- | --- | --- |
| Check | `check --state STATE` | Fresh behavior and a receipt for every adopted claim. |
| Trace | `trace --state STATE --claim second --withdraw binding.py` | Current and hypothetical withdrawals, surviving routes, broken premises, and individually decisive remaining inputs on a still-supported claim. Repeat `--withdraw` to model joint losses. |
| Monitor | `monitor --state STATE --session EDITOR --interval 0.5` | Poll an editor without hooks. Prints changed evidence, retries indeterminate checks and follows failures through repair. |
| Fix | `fix --state STATE --claim second --session EDITOR` | Replay one claim and return the case, expected and observed values, affected inputs and opted-in excerpts. The editor chooses the patch. |
| Audit | `audit --state STATE --session EDITOR` | Recompute the hashes of the session’s linked observations and adoptions in chronological order. |
| Gate | `gate --state STATE` | Replay every adopted claim. Exit 0 for all passing, 1 for observed failures with determinate results, 2 for indeterminate or missing evidence. |

Ordinary post-edit hooks rerun a claim when all its sufficient routes are invalidated, or when the session already owes a replay. They name intact alternatives when prior evidence can be reused. Returning to previously passing bytes after a failure triggers another execution. A replay checks the current tree even when its bytes match a cached result.

## Gate a consequential action

```sh
mathgraph-assure gate --state /path/to/state && ./publish-preview
```

For a tool exposed directly by the editor, add `--guard-tool publish_preview` to `install`. Each supplied literal tool name receives a pre-action check. A failure or indeterminate result requests denial. A passing result defers to existing agent permissions. `--require-pass` also requests a fresh replay when the agent wants to stop. Client hooks depend on the client honoring the registration, event and timeout. A separate CI gate can enforce its exit status for a protected operation. Bind that gate to the revision being published and use a trusted adoption and checker in CI.

The adoption, per-session head and hash-linked observations live in local state. Hash verification can detect changed or missing referenced records. An actor with control of the entire state can replace it. Snapshot checks cover declared files at their observation points. An unobserved intermediate edit or an undeclared dependency can escape them. A passing executable witness establishes the behavior exercised by that witness.

## Require a check on pull requests

The composite action in `.github/actions/adopted-behavior-gate` accepts full base and candidate commit IDs, a standalone executable witness path from the base commit, and a digest-pinned Docker image containing the witness runtime. It adopts the passing base, checks the proposed commit with the same witness, and prints a receipt naming both commits. A change to the witness or declaration requires a separate adoption review. The witness runs as a non-root user with a read-only project mount and temporary writable storage in `/tmp`. Docker must be available on the Linux runner.

A consuming repository can use this job in a `pull_request` workflow. Replace the MathGraph revision, image digest and witness path with reviewed values. To enforce it at merge, select **Adopted behavior** as a required status check in that repository’s ruleset.

```yaml
jobs:
  adopted-behavior:
    name: Adopted behavior
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: metalogiclabs/mathgraph/.github/actions/adopted-behavior-gate@REVIEWED_COMMIT_SHA
        with:
          base: ${{ github.event.pull_request.base.sha }}
          head: ${{ github.sha }}
          checker: ci/check-claim
          image: your-runtime@sha256:REVIEWED_IMAGE_DIGEST
```

For a `pull_request` run, `github.sha` identifies the test merge of the proposal and the current base. Use that merge revision when the check governs integration. Passing on the source branch alone can miss a behavior change caused by combining two independently passing branches. The action also exposes its JSON receipt as a step output named `receipt`.

## Reproduce the native transport tests

Install the package and the client versions in the dedicated workflow. Run the following from a disposable checkout using a fresh client profile.

```sh
python tests/codex_native_roundtrip.py --receipt codex.json
python tests/claude_native_roundtrip.py --receipt claude.json
```

Both tests make real edits and inspect the next requests received by scripted loopback providers. The second edit is conditioned on the failed observation reaching the request. These tests measure native delivery. Model-selected repair and the authenticated Devin session are separate qualifications.
