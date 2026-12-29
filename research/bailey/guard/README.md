# When to leave turn commands alone

Use the existing sustained-turn estimator and reference-free bearing votes from the [field replay](../field/TEMPORAL.md). Each turn direction must have at least 20 votes in each half of calibration. In every cell, a strict majority must be closer to the fitted multiplier than to unity. The cell count copies the existing minimum per fit. The comparator requires only the implied total of 80. Every rejected change leaves the original commands intact.

The original midpoint and the direction of its errors were known when designing this rule. That includes the fact that all three regressions had fewer than 40 votes. This is retrospective. Count-only is an essential control. The quarter and three-quarter splits test sensitivity without changing the rule. Their test windows overlap each other and the original evaluation. None is an independent field population. The middle split must reproduce both previously recorded errors before reporting a result.

The code uses anonymous measurements after static class filtering. No robot ID, dataset ID, position reference or future performance enters selection. Episode boundaries, camera eligibility and Vicon scoring follow the existing protocol. All three splits are computed before opening the ground-truth file. No scan rejection is combined with this test. Votes from nearby scans can be dependent. Support is descriptive and provides no statistical confidence guarantee.

Lean checks the necessary count, gives an example showing the count alone cannot certify coverage, and shows why an unrestricted future can reverse the ordering of two different predictions on a fixed prefix. The proof does not establish accuracy of the estimator.

## Delayed recheck

The direction-and-time rule missed a beneficial correction and accepted a harmful one at the quarter split. We retained the simple 80-vote comparison and added an exploratory recheck. After 80 calibration votes, use the frozen candidate only while at least 11 of the last 20 eligible intervals prefer it over unity. Votes are released strictly after the 150 ms stability check. The replay precomputes the vote stream, then updates at command timestamps. This policy has no timeout if informative scans stop. Earlier wrong updates can affect the current state until the next map reset.

One-third and two-thirds training cuts are additional timing stress tests. They use the same 120-second rounding and overlap previously examined data. Report every comparison, including losses. The new Lean theorem concerns the exact arithmetic margin of a 20-vote window, conditional on a binary vote model. It does not prove that any vote is physically correct.