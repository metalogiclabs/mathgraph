# Finite open-case search: R(B7,B11), 5 December 2026

Source frontier checked before the run: Leaps in Bounds reports lower 37 and
upper 38, at https://leapsinbounds.org/constants/book-ramsey-7-11/ . A valid
37-vertex graph would prove equality 38; independently verified exclusion of
all 37-vertex graphs would prove equality 37. Neither is presumed achievable.

The exact encoder has one edge variable per vertex pair and exact indicators
for all-red and all-blue triangles. At most six red triangles may share an
edge; at most ten blue triangles may share an edge. Separate direct adjacency
checking validates any SAT witness. A solver timeout or resource limit is UNKNOWN.

Goodman's triangle identity and the book restrictions imply, for N vertices
with red degrees d_v,

sum_v [3*d_v^2 - (3*(N-1)+r-s)*d_v + (N-1)*(N-s-1)] <= 0.

This follows by counting monochromatic triangles as
C(N,3) - (1/2)*sum_v d_v*(N-1-d_v), then using
3*T <= (r-1)*E_red + (s-1)*E_blue.

For N=37,r=7,s=11, the degree cost has minimum -1. Consequently each individual
degree must lie from 14 through 20; any degree outside that interval costs more
than the other 36 vertices can offset. Some degree must be at most 18, because
all degrees at least 19 have strictly positive cost. Choose a minimum-degree
vertex as vertex zero, and relabel its neighbors to 1,...,d_0. This covers all
graphs in the five cases d_0=14,...,18. All remaining degrees are at least d_0.
Exact degree selectors and the global degree-cost inequality are encoded too.

Validation before the run: every one of the 1,024 labeled five-vertex graphs
was checked for each of five book-size pairs against both the plain triangle
encoding and the encoding with the Goodman filter. All 5,120 graph/parameter
cases agreed with direct adjacency checks. This finite calibration is not a
formal proof of general semantic faithfulness.

Budget: 180 seconds per case, at most 128 MiB of proof output per case, native
CaDiCaL. Every UNSAT result must be separately checked by drat-trim. A new global
bound requires all five cases, semantic soundness of the encoding and degree
reduction, and fresh novelty reconciliation. Partial cases are finite scoped
results only. No run duration, branch name or score proves a mathematical claim.
