First freeze. No scoring until the forecasts are committed. Six deliberately chosen
mathematical sequences, not randomly sampled repositories. For generations 1 to 3
respectively use odd double factorial and factorial squared, Catalan and balanced
trinomial coefficients, alternating sign matrix product and cumulative Catalan.
Train at indices 0..15 and score every index 16..31 by separately implemented
integer formulas. Require 96/96, full agreement on training values, no changed
models and exact independent replay. A recurrence-first baseline may test
up to three schemas from scratch with identical samples and degree cap.
Report ties. Fibonacci is a refusal control for the frozen schemas.

Development includes all 39 historical factorial misses. The new learner takes
a denser training prefix than the old six samples. It adds at most one adjacent
operation or enables a denominator per step. Parent-only fit must fail. At
steps two and three roll back the previous edit and repeat one-step search,
then restore. This tests local dependency only. Human choices include arithmetic
operators, normalization Q(0)=1, degree caps 5, curriculum and fixed search code.
The generated schema is inherited, the search algorithm itself is unchanged.

## Reproduction

Install the repository with pip. From research/recursive run python trial.py,
python -ISB audit.py, python cost.py and Lean 4.36.0 on Law.lean and the
generated Certificates.lean with -DwarningAsError=true. The first command
requires the installed mathgraph-recursive CLI. For individual discovery
requests pipe JSON such as the following into mathgraph-recursive.

    {"parent":["",false],"samples":[1,2,6,24,120,720,5040,40320,362880,3628800,39916800,479001600,6227020800,87178291200,1307674368000,20922789888000]}

The first element of the result is the next parent. Each operator transforms
a row to next op current. The boolean enables rational readout. Coefficients
start with the constant. UNKNOWN is relative to this finite search.
Cold evaluation takes [model, length] on stdin via python -m mathgraph_check.recursive_vm.

## Observed results

Forecast commit ffdc780d4ae40da8fdfd972e4e2ac15863d957a7.
All three stages scored 32/32 withheld, as did the specialized baseline.
Counts of attempted linear systems from cost.py follow. Different systems
cost different amounts, so these counts cannot establish a runtime speedup.

| Generation | Development | Reuse | Baseline on same two targets |
|---|---:|---:|---:|
| 1 | 62 | 5 | 78 |
| 2 | 11 | 18 | 90 |
| 3 | 157 | 18 | 162 |
| Total | 230 | 41 | 330 |

The discovery path including development needed 271 attempts. This excludes
QA reruns, ablations and proof checking for both methods. Both methods use the
same fitter. The comparison measures search order under the chosen curriculum.
There is no proof that the schema found is minimal or uniquely identifiable.
Lean checks conditional reconstruction for arbitrary lengths and concrete
recurrences at every available index. It does not verify Python or infer that
the six oracle formulas satisfy those recurrences beyond the tested interval.
