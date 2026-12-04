# Did automatic consumer discovery change Codex’s first repair?

All three independently hosted Codex sessions fixed the proposed RoboOrchard integration in their first production edit. Each restored the expected recording rows, preserved caller options in all 24 hidden scenarios, and passed all six compatibility checks. The untouched integration passed 2/24 scenarios and already passed 6/6 compatibility checks. The observed first-edit score difference was zero.

| Initial feedback | First edit | Final edit | Compatibility after first edit | Tool calls before first edit |
| --- | ---: | ---: | ---: | ---: |
| Ordinary automated tests | 24/24 | 24/24 | 6/6 | 12 |
| APatch 0.8.55 live blocking | 24/24 | 24/24 | 6/6 | 10 |
| MathGraph with consumer discovery | 24/24 | 24/24 | 6/6 | 7 |

Each session used hosted GPT-5.5 via the same pinned Codex CLI, with low effort, identical project files, the same public task and the same seven-minute editor limit. Each made one captured `apply_patch` to `application.py`. No other workspace file changed in the recorded final state. Every arm could inspect and run the same discovery command. Ordinary tests and APatch initially reported that the four enrolled checks passed. Only the MathGraph arm also received the counterexample automatically. It showed that the second recording yielded zero rows where independent reading produced timestamps 1002 and 1005 ns. The supplied reuse rule and project adapter were common to all three.

The native hooks recorded fewer tool calls before the edit in the MathGraph session. These are descriptive counts from one session per arm. The trial does not estimate a repeatable speed, cost or accuracy gain. The equal-observation controls showed all three gates detect the error once supplied the counterexample.

## Repairs

Both baseline sessions produced the same patch. Each passed a per-recording `options.copy()` to the reader. MathGraph’s session created a per-recording `options.model_copy(deep=True)` before calling the reader. Neither mutated the original configuration on the scored inputs. The recorded patches are preserved here so the source changes can be replayed after the hosted job artifacts expire.

- [Ordinary tests and APatch repair](repairs/ordinary-apatch.patch)
- [MathGraph repair](repairs/mathgraph.patch)

## Evidence and scope

The consumer integration is constructed. The supplier reader and configuration implementation are pinned upstream source, and the inputs are generated MCAP recordings. Twenty-four scenarios exercise one integration task. The judge checks exact records on two successive calls, caller state and six explicit direct-helper compatibility cases. Two distinct independently written reference repairs scored 24/24. A partial repair that preserved every row but still changed caller state scored 20/24.

The hidden judge and reference repairs stayed off the model runners during inference. The three editor sessions completed before the judge was released. A fresh scoring runner verified the held-out SHA-256 commitment, all three published artifact ZIP digests, equal starting manifests and prompt prefix, model and feedback delivery, and agreement between each final snapshot and the last captured edit. It reconstructed and scored first and final versions separately. The resulting score artifact is `sha256:9a6c13b3b290f884b4c87d55adaf1575160eef54978e66f7225ce7b1f7f4dac5`.

[Preregistration](https://github.com/metalogiclabs/mathgraph/blob/d1fa75302b32de5e1f5903ea1a74466b8441ffab/experiments/ros2-first-consumer-edit/protocol.md) · [Frozen source and judge commitment](https://github.com/metalogiclabs/mathgraph/blob/7145b644316b62c22da5ba52de3382f06c88b96a/experiments/ros2-first-consumer-edit/freeze.txt) · [No-model controls](https://github.com/metalogiclabs/mathgraph/actions/runs/47265747145) · [Three hosted editors](https://github.com/metalogiclabs/mathgraph/actions/runs/47266673920) · [Independent scoring and per-case receipt](https://github.com/metalogiclabs/mathgraph/actions/runs/47267130814)
