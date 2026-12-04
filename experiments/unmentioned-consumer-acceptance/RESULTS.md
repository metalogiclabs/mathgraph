# Which compatibility checks should reach the next edit?

**4 December 2026.** Three Codex proposals tied under ordinary tests, strict APatch and MathGraph. In a separate seven-revision upstream history, deriving public calls from the old signature and examples exposed five incorrect revisions that all three original gates accepted. Running the generated evidence as an ordinary test or a strict APatch verifier gave the same verdicts.

## Blind model proposals

Each request named a supplier change and left its consumers unnamed. One independent hosted GPT-5.5 Codex editor proposed a patch per task. Every gate received exactly that patch. The 24 hidden scenarios per task stayed off all three editor runners. Each scenario checked seven consumer operations against an independent calculation. The complete score summaries matched across local and GitHub executions.

| Supplier change | Hidden scenarios, Codex | Inherited suite size | Automatically selected caller observations | Historical source, hidden | Deliberate fault, hidden |
| --- | ---: | ---: | ---: | ---: | ---: |
| `spy` | 24/24 | 817 | 10 | 24/24 | 2/24 |
| `windowed` | 24/24 | 777 | 30 | 24/24 | 6/24 |
| `last` | 24/24 | 839 | 18 | 24/24 | 2/24 |

All gates admitted the three model patches and the three upstream patches on these observations. All gates blocked the three deliberate controls. The original suites already caught those controls. There were three eligible model patches and zero false blocks. No model patch failed the independent hidden scenarios, so this trial cannot estimate a gate's acceptance rate for incorrect model patches. Replaying the same proposal also cannot measure how feedback affects the next edit. No runtime speedup was measured.

The earlier L4YAML first-repair trial measured that latter question directly. Ordinary tests, APatch and MathGraph each produced a correct first code edit on 24/24 hidden key mappings, 144/144 individual lookups and 8/8 compatibility checks. [Earlier first-edit trial](https://github.com/metalogiclabs/mathgraph/actions/runs/47029027618)

[Frozen protocol](protocol.md) · [Hosted editors](https://github.com/metalogiclabs/mathgraph/actions/runs/47268650509) · [Hosted scoring](https://github.com/metalogiclabs/mathgraph/actions/runs/47269321808) · [Exact model diffs](repairs) · [Per-task scores](results)

## What the 24 scenarios missed

The first historical `windowed` optimization scored 24/24. It still broke a caller entitled to request the next item. Its short-input branch returned a tuple of windows. Materializing that result as a list erased the distinguishing behavior.

The historical replay covered every first-parent revision from the original implementation through the reversal of a known keyword rename. We chose this history after identifying the rename. The iterator failure appeared during replay. For the selected public API, MathGraph derived nine legal calling forms from three literal examples in the old docstring and its former Python signature. It replayed each on the old implementation before comparing outcomes. Outputs distinguished an iterator from a tuple. Two separate consumer checks adjudicated the concrete consequences. [Historical protocol](signature-transfer/protocol.md) · [Upstream iterator type and public parameter](https://github.com/more-itertools/more-itertools/blob/b4e68d645a9815056678fa1795423eb18c6a2d44/more_itertools/more.pyi#L103)

| Upstream sequence | Revisions | Inherited suite + smoke, strict APatch, traced MathGraph | Generated public calls | Independent consumer outcome |
| --- | ---: | --- | --- | --- |
| First optimization and formatting | 2 | PASS on both | 6/9 each | Direct `next()` failed on a padded window |
| Further optimization | 1 | FAIL | 0/9 | Both consumers raised `UnboundLocalError` |
| Rename and two follow-ups | 3 | PASS on all three | 6/9 each | The old `seq=` argument raised `TypeError` |
| Revert the rename | 1 | PASS | 9/9 | Both consumers passed |

On all five additional catches, the inherited suite ran 777 tests and the earlier caller selection passed 30/30 observations. All six independently incompatible revisions failed the expanded evidence, and the restored revision passed. Strict APatch and direct ordinary checking reproduced all seven expanded verdicts when given identical generated cases. These are related development revisions of one function. Release exposure and incident impact are unknown.

The actual Codex `windowed` proposal passed all nine generated forms and both independent consumer checks. This distinguishes the historical first optimization from the model patch after both had originally scored 24/24.

Two examples make the next repair concrete.

- `next(windowed([7, 4], 4))` should yield `(7, 4, None, None)`. Two revisions raised `TypeError` because the return value was a tuple. The fix must preserve the iterator returned on the padded branch.
- `list(windowed(seq=[1, 2, 3, 4, 5], n=3))` should return `[(1, 2, 3), (2, 3, 4), (3, 4, 5)]`. Three revisions rejected the old public keyword. Upstream restored the spelling, and the same evidence passed again.

[Seven-revision CI and detailed artifacts](https://github.com/metalogiclabs/mathgraph/actions/runs/47269803972) · [Permanent revision scores](results/history.json) · [Nine generated calls and expected values](results/derived-cases.json) · [Upstream reversal](https://github.com/more-itertools/more-itertools/commit/53294a2cd4368a7c0fc20a8d5030c81e9e023028)

## Prospective transfer to boltons

We fixed the second project, module, eligibility rules, selection of consecutive stable tags, and generator before inspecting candidate changes or outputs. The four selected releases were 25.0.0, 26.0.0, 26.1.0 and 26.2.0. Six previously public functions changed across the three release pairs. The middle pair changed zero qualifying public functions. Upstream module tests passed on all three new versions (44, 44 and 50 tests).

| Version of the checker | Changed functions with evidence | Passing calls | Functions with UNKNOWN | Observed regressions |
| --- | ---: | ---: | ---: | ---: |
| Frozen transfer | 2/6 | 8/8 | 4 | 0 |
| After adding finite floating-point results | 4/6 | 20/20 | 2 | 0 |

The frozen checker covered `partition` and `split_iter`. A subsequent extension preserved exact finite Python floats, including signed zero, and covered `backoff_iter` and `xfrange`. This improvement was developed after observing the transfer gaps. The third-party release sample established additional reusable call coverage. Its sensitivity to real regressions remains unknown. The remaining `remap` and `research` examples rely on setup variables and callbacks.

[Prospective protocol before inspection](https://github.com/metalogiclabs/mathgraph/blob/f9b49982693c458161e69994ff97942f0dff2644/experiments/unmentioned-consumer-acceptance/transfer/protocol.md) · [Frozen transfer CI](https://github.com/metalogiclabs/mathgraph/actions/runs/47270203869) · [Matched numeric extension CI](https://github.com/metalogiclabs/mathgraph/actions/runs/47270354963)

## Decision for the next editor trial

Treat call discovery and repair as separate claims. We have evidence that deriving executable obligations can find public compatibility breaks missed by passing suites. Better first-edit repair by Codex remains unestablished. A discriminating next trial would freeze an independently selected, genuinely failing public caller before authoring feedback, deliver each arm's actual evidence to separate matched editor sessions, and capture the first source-changing edit. Include ordinary tests and APatch with the same generated evidence to check whether any benefit comes from discovery, feedback presentation, or both.
