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
