# Finite Ramsey continuation pilot — 5 December 2026 NZDT

The frozen experiment did not establish a new Ramsey bound or an advantage
for MathGraph-guided search. It did certify a finite distinction that
contradicts a universal empirical statement in another public report.

## Warranted finite result

For the exact 328 representatives in McKay's `r55_42some.g6`:

| Minimum one-vertex extension defect | Representatives | Evidence |
| --- | ---: | --- |
| Exactly 2 | 2 (zero-based rows 41 and 255) | Independently checked assignments plus checked at-most-one UNSAT proofs |
| At least 3 | 326 | At-most-two UNSAT proofs, independently checked by drat-trim |
| Unknown for this threshold | 0 | — |

Each representative's complement has the same optimum. This accounts for the
656 known cores by symmetry; it is not 656 independent solver tests. Source
catalogue completeness remains UNKNOWN. This does not prove R(5,5)=43.

Every original core was checked to contain no monochromatic K5. Every primary
encoder output was compared with a separate combinations encoder; graph6 input
was independently decoded with NetworkX. The named row-1 counterexample was
cross-checked using an explicit two-event prefix encoding, Glucose4 and a second
drat-trim-checked proof. A deliberately invalid proof was rejected.

The literal statement that every tested core has minimum extension cost two
in [this public report](https://github.com/antydizajn/ramsey-r55-verification/blob/main/paper.md)
is false for this catalogue and its stated objective. Observed paper blob:
`913c6408385845d0e713bbb85eee794f0fbb0b00`; retained source SHA256:
`05c1ad12be35d0eb46ac2aad6da0b2b520a4e4cc982c9b9e66853e7f19601e2f`.
The finding does not refute that report's separate zero-defect non-extension
result or selected-witness local observations.

The two-versus-all distinction is consistent with the earlier heuristic profile
in [the rigidity study](https://github.com/techno-optimist/r55-rigidity-certificates/blob/main/PAPER.md),
which found four two-defect cores among 656 and explicitly left exact minima
open. The finite correction here must not be sold as discovering those known
examples or changing the Ramsey frontier. Scientific novelty is not established.

## MathGraph reuse result

The frozen 16-source training split produced 16 independently requalified
support certificates and their color-complement transforms. Exact support
lookup had **0 hits on 310 held-out source graphs**. The equally informed
executable support-ledger control implements the same operation and ties.

The recorded sum of held-out solver/checker call wall times was 226.924 seconds.
Training calls added 11.122 seconds, support qualification 9.273 seconds and
lookup 1.346 seconds, with zero avoided calls. This is a replay cost accounting,
not a live independent three-system timing comparison; shared encoding/auditing
and human implementation time are excluded. Corpus run wall time with four
workers was 91.905 seconds.

An explicitly exploratory follow-up enumerated every coloring consistent with
each retained certificate's signed edge support (at most seven unconstrained
edges), checked base validity and matched by exact isomorphism and color reversal.
Each family yielded only its original catalogue class. There were no additional
held-out hits and no uncatalogued valid graph candidates. Thirteen of the 16
supports already fixed every one of the 861 core edges. This rules out reuse
through those particular fixed supports, not through every possible proof,
representation or mathematical lemma.

## Residual

The retained facts are too specific to the source constructions. A useful next
method must extract a more general mathematical obstruction and demonstrate its
validity and benefit on fresh problems. Adding a graph store or more source
certificates has not supplied that capability in this experiment.

The exploratory row-0 exact MaxSAT attempt timed out after 35 seconds and remains
UNKNOWN. No timeout or failed finite search was promoted to a theorem.

Protocol: [frozen contract](ramsey-continuations-20261205-protocol.md).
Reproduction: [native commands and scope](ramsey-continuations-20261205-replay.md).
Primary run code pin: `3fb6b26` (full hash in the proof packet).
