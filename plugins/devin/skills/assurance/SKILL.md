---
name: assurance
description: Explain and use a maintainer-enrolled MathGraph behavioral assurance witness without changing the adopted contract.
---
# MathGraph assurance

This skill does not enroll or modify requirements by itself. A maintainer must review the claim, witness, dependencies, expected observations and passing baseline independently of the editing agent.

Use the project-local MathGraph engine and state designated by the maintainer. If no state is configured, report NOT ENROLLED; do not invent a PASS.

After a hook reports FAIL, inspect the adopted claim and observed mismatch before choosing the next edit. Preserve the checker, expected observations and casebook. UNKNOWN means evidence is unavailable or invalidated, not that the behavior is correct. PENDING, if present in a project-local deferred hook, is not PASS.

For an explicitly enrolled project, use `mathgraph-assure check --state "$MATHGRAPH_DEVIN_STATE"` or the designated Python interpreter with `-I -m mathgraph_check.codex_hook check --state "$MATHGRAPH_DEVIN_STATE"`. A maintainer-controlled gate must independently recheck the final revision. Do not alter the state or re-adopt the claim merely to remove a failure. Do not claim that a hook alone enforces merge, publishing or completion.

For the installation and scope, consult the plugin README and MathGraph's codex-edit-assurance documentation. For a native qualification trial, retain the actual client transcript, exact revisions, raw receipts, verifier output and matching model/budget metadata.

For a comparison CANDIDATE, reproduce the named inputs, check the intended decision independently and replay after repair. A passing enrolled claim can coexist with a disagreement. NO_DISTINCTION_FOUND covers only the supplied pairs. Both routes may be wrong. Report missing or partial oracle coverage explicitly.
