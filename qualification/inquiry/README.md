# Active inquiry from partial contracts
Freeze before execution. Human boundary: select clauses, give executable
semantics and candidate observations. No claim of discovering intent from
natural language. No native output or policy labels supplied to search.
No external blinding. No inference from a solver timeout to silence.

PKC #147 d23db195, NAIF m2q_c Particulars and Rotations Required Reading,
finding a quaternion from a matrix. Compare rotation-only with returning
the actual SPICE representative. Enumerate every signed four-tuple in
{-1,0,1} except zero, normalize by Euclidean norm, group by exact matrix
and retain integral matrices. Require unit length, the right rotation
and nonnegative scalar. Allow every pointwise choice satisfying these.
Candidate tests: positivity of each output component at each input.
Test the effect of dropping the nonnegative rule separately. Validate
against exact PKC entries and CSPICE N0067 after discovery.

YAML 1.2.2 §§3.2.1.3, 3.2.2.2, 7.1. Compare unfolding-only observation
with duplicate-key decisions for homogeneous unary sequence rings of
lengths 1..4. Use one representative per rooted isomorphism type, a
single tag, and assume equality is an equivalence, invariant to anchor
renaming. Enumerate all relations satisfying these constraints on this
fragment. Candidate Boolean tests are pair equality, including redundant
directions and self-tests. Use native raw parse and independent graph
construction on explicit mapping keys, swap order and rename anchors.
Test policy interventions separately. Raw parse acceptance is not an
equality verdict. Never let a clash with an explicit rule become a policy.

For both, group tests by the same unordered split, exclude constants,
and seek the smallest fixed set preserving every consequential distinction.
Require independently replayable lower bounds, countermodels, and checks
for contradictory and insufficient inputs. Counts are vocabulary-relative;
an authority may answer many examples with one general rule.
