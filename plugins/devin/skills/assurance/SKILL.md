---
name: assurance
description: Explain and use a maintainer-enrolled MathGraph behavioral assurance witness without changing the adopted contract.
---
# MathGraph assurance

This skill does not enroll or modify requirements by itself. A maintainer must review the claim, witness, dependencies, expected observations and baseline independently of the editing agent. Standard claims and task preservation checks must start passing. Each reviewed achievement must start with a reproduced failure.

Use the project-local MathGraph engine and state designated by the maintainer. If no state is configured, report NOT ENROLLED; do not invent a PASS.

After a hook reports FAIL, inspect the adopted claim and observed mismatch before choosing the next edit. Preserve the checker, expected observations and casebook. UNKNOWN means evidence is unavailable or invalidated, not that the behavior is correct. PENDING means the latest snapshot is still being checked. Use the designated interpreter with `-I -m mathgraph_check.codex_hook status --state "$MATHGRAPH_DEVIN_STATE" --session SESSION_ID` when the actual session ID is available.

For a task review, distinguish preservation failures from unmet achievements. During an intentional negative test restore the test change before diagnosing the clean version. Check the reported observations before acting on suggested next steps. READY_FOR_REVIEW covers only the enrolled checks. Describe any remaining gaps, including unassessed obligations. Never interpret a catalogue link as evidence.

For an explicitly enrolled project, use `mathgraph-assure check --state "$MATHGRAPH_DEVIN_STATE"` or the designated Python interpreter with `-I -m mathgraph_check.codex_hook check --state "$MATHGRAPH_DEVIN_STATE"`. A maintainer-controlled gate must independently recheck the final revision. Do not alter the state or re-adopt the claim merely to remove a failure. Do not claim that a hook alone enforces merge, publishing or completion.

For the installation and scope, consult the plugin README and MathGraph's codex-edit-assurance documentation. For a native qualification trial, retain the actual client transcript, exact revisions, raw receipts, verifier output and matching model/budget metadata.

For a scoped task, check the reported counterexample against its parent condition and the cited requirement. If two readings disagree, give a concrete distinguishing input and report the ambiguity. Keep changes within the approved region. Inspect linked consumers when an earlier PASS is withdrawn. Recheck both regions after editing and report the exact extent and remaining uncertainty.

When an advisory raises a CANDIDATE, reproduce the input and check the governing requirement and relevant consumers. A fitted pattern can be wrong, particularly when there is an intentional exception. Preserve documented exceptions. If requirements leave two plausible answers, report the input and both outcomes. Do not edit solely to silence the advisory. Report the assessed scope separately from open questions.
