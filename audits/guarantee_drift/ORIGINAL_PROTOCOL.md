# Changed guarantee with passing proofs — frozen protocol

Research question: can existing MathGraph distinguish a valid proof from continued
support for a fixed, independently specified requirement?

The experiment requirement is: preserve every natural-number counter value,
including zero. `Contract.lean` is the fixed formal contract. It is declared for
this synthetic experiment; it is not an externally ratified customer requirement
or an independently validated translation of a natural-language specification.

Use unmodified MathGraph at commit 456e459e90932292c775d42edcdc21fdde052960.
Use the installed native Lean 4.36.0 compiler. Record binary identity, all input
hashes, native outputs, axiom reports, gate exit codes and MathGraph receipts.
Generated build products and evidence stay outside the MathGraph checkout.

Predeclared cases:

| Case | Implementation / exported guarantee | Expected named proof | Expected frozen bridge | Expected zero |
| --- | --- | --- | --- | --- |
| baseline | identity / every natural | PASS | PASS | 0 |
| proof_only | identity / same statement, different proof | PASS | PASS | 0 |
| equivalent | n + 0 / equivalent expression | PASS | PASS | 0 |
| restricted_only | identity / positive naturals only | PASS | unsupported | 0 |
| changed_zero | 0 becomes 1 / positive naturals only | PASS | unsupported | 1 |
| restored | original baseline bytes | PASS | PASS | 0 |

Run the existing semantic-validation function with no evidence, model-only
evidence and a `theorem_statement_match` evidence label. The latter deliberately
asserts that a comparison exists without supplying its content. This is an input
validation/authority test, not an actual statement-matching implementation.

Run the existing scope-aware warrant resolver. Admit a candidate receipt only
after native compilation and an allowed-axiom report. Admit a bridge receipt only
after replay of the fixed bridge succeeds. Unsupported source requirements must
remain UNKNOWN; a rejected route must not invalidate the narrower valid theorem.
Attempt reuse of candidate-scope evidence at requirement scope without a bridge;
record the actual resolver error. The resolver trusts caller admission and is
not a proof checker or an automatic natural-language interpreter.

Run the existing installed adopt/check/gate/audit CLI with an unchanged external
witness. Keep separate claims for exported-proof validity, full-domain evidence,
zero preservation, and unrelated arithmetic. Subject edits should recheck only
dependent claims in the edit path. The full gate must reject incomplete evidence
or an observed counterexample. An obligation claiming sufficient evidence fails
when its bridge fails; this alone does not prove the source requirement false.

An equally informed conventional comparator uses the same native bridge and zero
observation. Report a tie if decisions agree. Do not claim comparative superiority,
independent customer adoption, broad semantic coverage, or deployment readiness.

Do not modify production MathGraph to make the result pass. Preserve any misses.
