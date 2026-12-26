# Consequence Frontier (bounded research experiment)

This is a research-only branch, not a product release or an aerospace qualification.
It extends observation sufficiency to loss-bounded decisions: a decoder must have an
acceptable action on every world in an evidence fiber. The loss table and admissible
worlds are explicit assumptions, not inferred mission-risk estimates.

## Frozen protocol

- Action choices: negative, positive or defer. Wrong-decision loss is 1 for
  ordinary cases and 100 for declared critical cases; defer costs 10 and 5
  respectively. These deliberately stylized, predeclared costs test the model.
- Native baseline: trust the binary64 sign. Candidate evidence: reverse grouping
  or critical flag, one measurement each, equal budget. The algorithms receive
  the same finite training rows and are compared on total and worst loss, wrong
  critical decisions, defer count and unknown observations.
- Select a deterministic policy on training data only: minimize total loss vs
  minimize worst loss. Enumerate all menus and all decoder assignments separately
  to check the objective. A seeded panel of 100 additional arbitrary finite
  tables verifies exactness of both optimization objectives.
- Holdout: fresh powers outside training, cancellation and dot-product inputs
  generated from the runner seed after the source is committed. No selection
  on holdout, no retuning. The panel is designed, not externally blinded; it
  uses the same arithmetic principle and does not demonstrate new repository
  transfer. The second panel deliberately violates reliable critical flags.
- Python binary64 and an independently compiled C executable must give
  identical observed decisions. Exact rational and high-precision decimal
  reference decisions must agree. This is an executable numerical model,
  not an upstream project run.
- Transfer gate: no critical wrong decisions and worst loss no higher than
  training. Expansion gate tests the same bound after dropping the flag
  reliability assumption. A failed gate is evidence, not a CI harness failure.
- Lean proves the abstract feasibility, refinement, counterexample and collision
  implications for arbitrary world types. It does not certify the Python solver,
  the native numerical model, the chosen loss table or the world set.

Future qualification requires owner-approved consequence models and independent
historical PR custody, before widening any claim.

Run from this directory:
```sh
cc -std=c11 -O2 -fno-fast-math -ffp-contract=off native.c -o native
python3 frontier.py --seed 1234 --native ./native
lean Frontier.lean
```
