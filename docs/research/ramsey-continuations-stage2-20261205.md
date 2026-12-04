# Continuation stage 2 — transfer, cost and an actual open case

The first source-clause cache failed on 310 held-out (5,5) cores. Stage 2 tested
a standard, more general operation: k clause-disjoint UNSAT supports imply
at least k distinct violated clauses for every assignment. Each support was
reproved in isolation and independently checked before composition; the replay
checks actual proof bytes, hashes, source membership and disjointness. This is
ordinary core packing, not automatic invention of a new operation language.

## Fresh-family result

Input: all 37 McKay/Exoo (4,6,35) source graphs. Row zero was an exploratory
probe; the remaining 36 were not used to choose the operator.
SHA256: 89a39d9cccb6a538e8d71d8e82abf84030ff9cde400727291b978fbad0003fc3.

The operation produced checked lower bounds on all 36: 32 at least two and four
at least three new forbidden cliques. These are lower bounds, not exact minima.
Every bound was independently confirmed by a monolithic at-most-(bound-1) CNF
and checked DRAT proof. The composition was separately replayed for each case.

The operation cost 12.146 summed call seconds versus 4.951 for direct checking;
the median per-instance ratio was 2.573. Direct checking was faster in every
one of the 36 cases. The packing time omits a second replay pass, so adding that
pass cannot establish a speed advantage. There is no demonstrated economic,
performance or unique MathGraph advantage. The pilot was an adaptive follow-up,
not an independent blinded trial of automatic invention.

## Global open-case search

Before searching, the live source for R(B7,B11) reported 37 <= R <= 38:
https://leapsinbounds.org/constants/book-ramsey-7-11/ . A 37-vertex witness or a
complete verified exclusion would close that gap. The exact triangle-indicator
encoder, Goodman degree filter and symmetry reduction were calibrated on all
1,024 five-vertex graphs for five book-size pairs before the open-case run.

The degree-cost inequality restricts a minimum degree to 14,...,18. The first
four native cases (14,...,17) hit their 128 MiB proof-output limit, not a proved
mathematical obstruction. They remain UNKNOWN. A later run of degree 18 hit
its 64 MiB proof limit and also remains UNKNOWN by that solver boundary.
The rejected unverified traces are represented by hashes, logs, source pins and
reconstructable CNF inputs; their bulky incomplete proof bytes were removed.

Adding the independently derived local degree-balance inequality changed the
degree-14 case: CaDiCaL returned UNSAT and drat-trim verified the proof (5,724
input clauses and 6,461 proof lemmas in the checked core). This is one finite
excluded case under the documented encoder and combinatorial reductions. It
does not exclude minimum degree 15,16,17 or 18 and does not change the global bound.

The local degree-14 arithmetic has a short interpretation. A degree-14 vertex
uses 33 of the available 37 units of shifted Goodman cost. All other degrees
must be 17 or 18, with at most four 18s. Its 14 neighbors have degree sum at
least 238; its 22 nonneighbors have degree sum at most 378, giving a difference
at least -140. Book-freedom requires that difference at most -144: contradiction.

## Conditional trace route — scope remains explicit

If the minimum degree is 18, Goodman equality would force 18-regularity and
the strongly regular parameters (37,18,6,11). The resulting adjacency relation
A^2=7I-5A+11J yields trace powers 37,0,666,3996,116550,1818846.
For a loopless graph, the trace of the fifth power is divisible by five:
rotation groups closed five-step walks into five-element orbits, while fixed
walks would require a loop. But 1818846 has remainder one modulo five.

`Research/BookRamsey/TraceArithmetic.lean` kernel-checks the conditional exact
arithmetic contradiction under explicit trace and divisibility premises. The
general graph-to-premises bridge is not formalized here. Do not promote this
conditional endpoint as a fully machine-checked degree-18 graph exclusion.
The elementary mathematical argument and the conditional kernel result are
retained separately from the native UNKNOWN.

## What changes in the research diagnosis

There are three distinct gates: valid evidence retention; a mathematically
sound operation that applies in another context; useful improvement in future
problem solving. The first cache did not transfer; standard core packing did
transfer but lost on measured cost. The local degree relation improved one
actual unresolved branch. None establishes a general discovery advantage or
a new global Ramsey theorem. The next decisive residual is the actual
minimum-degree 15/16/17 frontier plus full qualification of the degree-18 bridge.
