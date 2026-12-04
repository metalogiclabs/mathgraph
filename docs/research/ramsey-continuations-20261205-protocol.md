# Ramsey extension pilot — frozen before the corpus run

Objective: test exact support reuse across a real Ramsey catalogue, while
distinguishing known facts, heuristic minima, checked lower bounds and unknowns.
This is a bounded feasibility experiment, not a claim to solve R(5,5).

Input: Brendan McKay's r55_42some.g6, 328 complement-class representatives,
SHA256 067902e853d87b49bcef0d1d4c0e3bbadd238ee18bc65341b079a3ca4780eccb.
The source set is not assumed exhaustive. Complementation preserves the minimum
extension defect; 328 explicit tests must not be described as 656 independent tests.

Primary task: decide whether each core admits a one-vertex extension creating
at most two new monochromatic K5s. This cannot improve the global Ramsey bound.
The one-off exploratory probes of source rows 0 and 1 preceded this freeze:
row 0 exact optimization timed out after 35 seconds; row 1 at-most-two was
solver-UNSAT in about 0.56 seconds without a checked proof. Exclude both from
any claimed unseen evaluation.

Split: sort remaining rows by SHA256 of their graph6 bytes. First 16 form
training. All other rows are held out. No target results may choose the support
rules. Rules require a new independently checked proof of the reduced support.
Include the literal-negated support as a color-complement equivalent, with
that transformation recorded. No vertex alignment or target-specific rule edits.

Comparison: (A) cold CaDiCaL and independent drat-trim for each target;
(B) MathGraph exact support-subset lookup, falling back to the identical cold
solver/checker; (C) an equally informed executable support ledger using the same
subset operation. B and C are mathematically identical here: a tie does not
establish unique MathGraph advantage. Also count exact full-formula cache hits.
Report actual training, support qualification and lookup costs, not just avoided
calls. The replay comparison uses the recorded cold calls plus measured lookups;
it is not a live independent timing trial of three complete search systems.

Verification: audit every encoder output against an independent combinations
encoder. Accept SAT only after independently counting its actual new cliques.
Accept UNSAT only after drat-trim verifies the exact CNF's DRAT certificate.
Check original core validity separately. Solver/checker timeout or failure is
UNKNOWN and cannot populate the obstruction store. No finite-search failure
becomes a global mathematical statement.

Budgets: four local worker processes; 20 seconds per solver or checker call;
the entire 328-row at-most-two census. One reduced-support qualification per
training UNSAT result. Further optimization is exploratory and reported separately.

Decision: exact support hits on previously unseen source rows establish only
bounded conditional reuse. Zero hits rejects this unchanged-label transfer
route. Better search, new lower bounds, automatic representation invention,
catalogue completeness and the exact Ramsey number all remain UNKNOWN unless
separately established. Existing non-extension and published two-defect examples
are prior results, not discoveries of this pilot.
