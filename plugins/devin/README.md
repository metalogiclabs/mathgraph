# MathGraph Assurance for Devin (candidate)

This native Devin plugin packages an opt-in post-tool hook and an assurance skill. It delegates all judgments to the existing MathGraph engine. It does not install a verifier, enroll a claim, change permissions, or enable a merge gate automatically.

The native package is a candidate until installed and exercised in an authenticated Devin session. The managed web marketplace is a separate closed-beta surface. Project-local hook support and plugin transport are distinct.

## Install locally

Use Linux or macOS, Python 3.10+ and a disposable project. Review this source before installing. Clone this repository at the reviewed candidate revision and create a dedicated virtual environment outside the subject project. Install MathGraph into it (`python -m pip install /absolute/path/to/mathgraph`). Record the engine commit and installed Devin version.

The maintainer, not the editing agent, supplies a reviewed executable witness and `.mathgraph/claim-dependencies.json` in a known passing checkout. Use an absolute private state directory outside that checkout and a short witness budget:

```sh
export MATHGRAPH_DEVIN_PYTHON=/absolute/path/to/venv/bin/python
export MATHGRAPH_DEVIN_STATE=/absolute/path/to/private-state
"$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook adopt \
  --root /absolute/path/to/subject --state "$MATHGRAPH_DEVIN_STATE" \
  --checker /absolute/path/to/reviewed-witness --timeout 10
devin plugins install /absolute/path/to/mathgraph/plugins/devin
cd /absolute/path/to/subject
devin
```

Check `/hooks` and `/mathgraph-assurance:assurance` in the client. An unconfigured plugin is intentionally inert. An invalid configured engine produces UNKNOWN. The hook is synchronous with a 120-second host limit; use a short total witness budget well within that limit. Do not enable this bundle and the existing project-local post hook together. For long checks use the existing project-local deferred registration instead until native plugin deferral is qualified. Do not assume the plugin sees environment variables in cloud sessions: verify on that surface explicitly. Cloud plugin upload requires appropriate beta access and permissions.

## Admission gates

1. Unconfigured plugin must be inert. Configured invalid engine must never report PASS.
2. Install the plugin in a fresh authenticated Devin CLI profile; confirm loaded hook and skill.
3. Independently adopt a passing disposable claim. Have Devin make an edit that fails it, observe native FAIL feedback before the next edit, restore behavior and observe PASS. Withdraw the checker and require UNKNOWN. Audit the exact receipts and verify the final revision.
4. For a comparative L4YAML trial, first reproduce this transport calibration; do not count it as a discovery or autonomous-repair advantage. Then have an independent maintainer select a new task and held-out tests before either session. Use identical clean source, task, visible tests, model, permissions, wall/token budget and initial evidence. In arm A disable this hook and all other MathGraph hooks; in B enable it. Randomize execution order, isolate profiles/worktrees, retain both outputs, score externally and record ties, failures, missing evidence, and cost. No exposed fixture may count as an unseen result.
5. Cloud installation and post-tool delivery must be verified separately with native evidence before making a cloud claim.

This is not a sandbox or independent authority against an agent with control of the interpreter, state, checker, or full filesystem. Use separately controlled final verification for protected decisions. Hooks may be skipped or timed out by the host. Scope is the declared inputs and observations, not complete program correctness.

See [engine installation and boundaries](../../docs/codex-edit-assurance.md) and [Devin's plugin specification](https://docs.devin.ai/cli/extensibility/plugins/overview).
