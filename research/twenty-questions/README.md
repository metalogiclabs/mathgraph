# Twenty Questions with teams

How many yes/no questions guarantee recovery of an unknown grouping? Teams have no names. A question can be any predicate of the equality pattern of up to three people. Each answer costs one bit, and the next question may depend on all previous answers.

| People | Groupings | Unrestricted | At most three people |
| --- | ---: | ---: | ---: |
| 4 | 15 | 4 | 4 |
| 9 | 21,147 | 15 | 15 |
| 10 | 115,975 | 17 | 18 |
| 11 | 678,570 | 20 | 21 |

## Where to read the proofs

- [Result.lean](Result.lean) combines explicit winning strategies and lower bounds for 10 and 11. The unrestricted benchmark is the shortest binary encoding up to team renaming. Each bit is an allowed unrestricted question.
- [First.lean](First.lean) proves `Threshold.first`. The restriction costs extra questions exactly when n ≥ 10. [Threshold.lean](Threshold.lean) handles the infinite tail.
- [LocalLimit.lean](LocalLimit.lean) proves `LocalLimit.unbounded`. For any fixed cap on pair comparisons per question and any fixed multiplier, sufficiently large instances exceed that multiplier times the unrestricted optimum.
- [Law.lean](Law.lean) proves the minimax recurrence for any specified binary question family and compatibility relation.

Two different groupings always disagree on at least one pair. Finding which pair to ask about is harder. Follow the answers consistent with everyone being on their own team. At 11 people, after five questions at least 33,256 possibilities can survive, while 15 further bits distinguish at most 32,768. [Lower.lean](Lower.lean) checks the impossibility certificates using [Verify.lean](Verify.lean). [Packed.lean](Packed.lean) connects the encoded strategies to the trees in [Optimal.lean](Optimal.lean).

## Replay

From this directory on Linux with elan and a C toolchain, run

```sh
sha256sum -c manifest.sha256
bash all.sh
```

The manifest contains the original checksums of the 34 proof inputs from the MathGraph proof archive. Lean 4.19.0 builds the native plugin from the supplied Lean files. No Mathlib or search software is required. The finite checks use `native_decide` and trust Lean's native compiler via `Lean.ofReduceBool`. The general recurrence and unbounded overhead theorem avoid that dependency. The build prints axiom reports. The model counts truthful answers in the worst case and assigns no cost to designing or evaluating predicates.
