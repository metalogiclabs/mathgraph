# Weighted moment bounds — generic mathematical qualification

This branch contains public mathematical proofs and exact arithmetic replay only.
It does not contain proprietary architecture designs or an aircraft optimizer.

## Scope

For nonnegative weights and values, define raw moments M_k = Σ a_i x_i^k.
The proposed universal certificate is M_2^3 ≤ M_0 M_3^2 for nonzero total
weight. A second theorem characterizes strict ordering for independent bounded
intervals. Moment bounds are standard mathematics; novelty is not asserted.

The independent Python replay uses exact integer arithmetic, a separate
implementation, exhaustive bounded checks and a fixed-seed multisample test.
The universal claims require successful Lean compilation; passing samples alone
do not warrant universal claims.

Background (not qualification of a new architecture):
- NASA Wind Tunnel and Hover Performance Test Results for Multicopter UAS:
  https://ntrs.nasa.gov/citations/20160007399
- NASA Multicopter UAS Performance Test:
  https://rotorcraft.arc.nasa.gov/Research/Programs/UAS_Performance_Test.html

## Evidence boundary

The mathematical theorem does not establish physical equivalence to an actual
aircraft or prove an optimal propulsion architecture. It is not experimental
validation, aerodynamic simulation, or a safety case. NASA documents are
prospective benchmark references, not a held-out replay result. No device
specifications, dimensions, control laws, or proprietary designs are published.

The ROS connector and local executor were unavailable when this branch was
created. The isolated GitHub Action is the intended native verification route.

## Replay

```sh
python3 qualify.py
lake env lean WeightedMoment.lean
```

The second command must be run in a Mathlib v4.19.0 project. The workflow pins
the matching Mathlib commit and records the theorem axiom report and arithmetic
results as artifacts. The workflow conclusion, not this README, determines
verification status.
