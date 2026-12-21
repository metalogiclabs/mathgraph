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

## Suggest the next comparison

When asked to distinguish possible string equality rules, use the installed
plugin's scripts/next-experiment.sh via sh with reviewed JSON on stdin.
Example: {"values":["A","a","b"],"observations":[[0,2,false]]}.
Observations are zero-based pairs and independent Boolean answers. Never
substitute model predictions for observations. QUERY returns a pair to check
with the maintainer's independent checker. Append its answer and repeat.
CANDIDATE means one behavior fits on this finite list under the supplied
grammar (up to two normalization operations). Equivalent formulas are grouped.
UNKNOWN means no conclusion. Never enroll a rule, change policy, or report
PASS from this output. Use the engine and plugin from the same commit.

## Infer a transformation from examples

For a reviewed complete JSON map of input strings to independent output strings,
run the installed plugin's scripts/infer.sh via sh with that map on stdin.
Include the empty input and every word through length five over a small alphabet.
The engine infers string outputs on transitions and at termination. CANDIDATE
covers the observed table only. Validate on fresh inputs before reuse. UNKNOWN
requires more evidence or a different model. Never change enrollment or grant
a passing verdict from this command.

## Sparse experiments

For prefix-emitting string transformations invoke scripts/sparse.sh with sh.
Start with {"alphabet":"abc","observations":{}} on stdin. For QUERY obtain
the independent output on input (including the empty string) and add it to
observations. Repeat until CANDIDATE or UNKNOWN. Experiments are a minimum
fixed suffix set for the inferred states, with total length as tie-breaker.
Validate the candidate against fresh cases. This mode assumes outputs only
grow as input extends. Do not grant PASS or substitute predicted answers.

## Infer a context bound from source

Install the matching MathGraph distribution with the source extra. For a
reviewed unary count expression run sh on scripts/source.sh with a JSON
array of records on stdin. Each record needs source (the expression) and
sha256 (independently pinned UTF-8 expression digest). Do not supply an
expected period, cutoff or labels. Counts are natural numbers. Only the
supported pure arithmetic fragment is admitted. CANDIDATE refers to the
extracted expression. Compare against the original native program and
check the generated Lean certificate before relying on the bound. Report
UNKNOWN on missing evidence. Never enroll or promote this output as PASS.

For the source-observable language use scripts/language.sh with the same input.
The result lists primitive observables and one representative per distinct
feature vector. Representatives cover rules that depend only on those
observables. The raw context bound can be larger. Do not assume this
covers unrelated code, changed source or inputs outside the count domain.

For finite binary native observations run sh plugins/devin/scripts/vocabulary.sh
with the same installed interpreter. Supply JSON with rows (equal-width
binary strings in context order) and sha256 of rows joined by one newline,
without a final newline. Each selected column is an executable continuation
index. Re-run these on fresh inputs and validate against all continuations
before relying on them. Digests bind observations only. Require separate
source identity and domain evidence. Never extrapolate beyond the matrix.

For pinned ASCII globs use sh plugins/devin/scripts/frontier.sh with JSON
array entries containing pattern and sha256 of its exact bytes. It derives
access words without response labels. Require the Lean closure certificate
and independent replay before relying on a candidate. UNKNOWN includes
unsupported syntax and incomplete saturation. Scope is raw case-sensitive
glob membership over non-NUL ASCII, excluding MIME priorities and file I/O.
