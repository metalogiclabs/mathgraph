# Consumer comparison replay · 13 December 2026

The question is whether a passing local check leaves two paths that disagree
on a downstream decision. These three known fixes were selected after reading
their diffs. The observer and input families were written with that knowledge.
No expected values from the fixes are in the comparison plans. The programs
under test supply both observations.

| pypa/packaging repair | Earlier module tests passed | Parent splits | After fix | Later module tests passed |
|---|---:|---:|---:|---:|
| [Requirement copies](https://github.com/pypa/packaging/commit/a03bde12d560b16b175c336c373040347773ce03) | 5,359 | 9/27 | 0/27 | 5,370 |
| [Embedded constraint](https://github.com/pypa/packaging/commit/5a7d3386d2777180a381eb947f21293124ce8df5) | 5,406 | 6/24 | 0/24 | 5,411 |
| [Wheel eligibility](https://github.com/pypa/packaging/commit/cf2cdf099375f7e208168cd2d8880699aeef0583) | 238 | 1/2 | 0/2 | 240 |

Run the [offline example](../examples/devin_consumers.py) per the
[setup instructions](../plugins/devin/README.md#compare-decisions-across-consumers).
Each history has four post-tool receipts for parent, fix, parent, fix.
The lightweight smoke claim passed throughout. Each pair of comparison reports
repeated exactly after withdrawal and restoration. No live Devin session was used.

- Copying a requirement with a nested prerelease override dropped 1.1rc1 from
  the eligible versions even though the printed constraint stayed the same.
- The standalone parser accepted `===foo, !=1` while a requirement containing
  that constraint was rejected.
- Reordering `none` and `cp316t` changed whether older wheels had abi3t or abi3
  tags. The observer sorts the set because preference order can legitimately vary.

Separately, run each checkout's tests with its own src first on PYTHONPATH,
using Python 3.12.16, pytest 9.2.0, plugin autoload off and pretend 4a7b5a6.
Run tests/test_requirements.py for the first two (one skip per checkout)
and tests/test_tags.py for the third. As a cross-check, use the fixed test
file with the corresponding parent src and pytest -k on these names.

| Upstream regression selection | Failures on parent | Passes on parent |
|---|---:|---:|
| test_requirement_copy_preserves_inner_prereleases | 3 | 0 |
| test_nonempty_arbitrary_version | 4 | 4 |
| test_no_abi3_in_threaded_interpreter | 2 | 1 |

Those tests support the defect families, not every generated pair individually.
The third selection includes a standalone ABI case outside our order probe.
The full module tests ran separately from the plugin. Their timings are not
a performance comparison.

An additional engine-only check on packaging a1527f8bed98d3faa41a83048564d02e56d20a76
found zero splits in 297 pairs. Compare SpecifierSet.contains(v) with nonempty
filter([v]) under each explicit prereleases argument (True, False, None).
Use the Cartesian product of the following constraints and versions.

```json
[["",">=1","<2",">=1,!=1.2","==1.*","~=1.0",">1","<=1.1","!=1.*","===1.1",">=1.0a1"],
 ["0.9","1.dev1","1.0","1.0+linux","1.1rc1","1.1","1.1.post1","2.0a1","2.0"]]
```

## Decision for the next live trial

Retire these examples from held-out scoring. Independently choose a new change
with two real consumers. Freeze the relation, legitimate exceptions, source,
judge and budget before viewing submissions. Give both sessions the same
observer, input generator, comparison script, documentation and normal tests.
Only vary automatic delivery. Measure whether each agent independently identifies
the consequential input before editing, correct final behavior, unnecessary
changes, human setup time, hook latency, retries, tokens and total elapsed time.
Score by task. Preserve negative controls and interruptions. If both solve the
task, correctness ties. If a cheap ordinary test is equally effective, keep it.
