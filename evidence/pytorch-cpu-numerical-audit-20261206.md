# CPU numerical audit — 2026-12-06 NZDT

Status: no original defect warranted. Executed locally against torch 2.10.0+cpu, build 449b1768410104d3ed79d3bcfe4ba1d65c7f22c0. CPU only; no current-nightly execution, no upstream submission.

## Optimizers
Independent NumPy float64 update formulas, 6 steps per configuration, fused/ordinary/foreach variants, contiguous/transposed/strided layouts, moderate finite values, maximize, weight decay, Adam betas/epsilon/AMSGrad, SGD momentum/dampening/Nesterov. Comparison rtol 2e-12, atol 2e-13, parameters and optimizer state.
- Adam/AdamW: 5,184 evaluations, 576 mismatches.
- SGD: 1,080 evaluations, 120 mismatches.
- All mismatches in fused non-dense layout class. Already documented in https://github.com/pytorch/pytorch/issues/205497 (2026-11-18). Reject novelty, not numerical finding.
- Source inspection of first-step SGD/GradScaler state suggested another lead; existing https://github.com/pytorch/pytorch/issues/201615 covers it. Not independently executed here.

## SDPA
1,280 comparisons (math and CPU flash), float32/float64, 5 rectangular/square shapes, two head dimensions, bool/additive/causal/no mask, default/zero/negative/positive scale, two layouts. Explicit double-precision scores, mask, safe softmax and autodiff reference; compare forward plus three gradients, tolerances 1e-5 or 1e-12. 1,216 pass; 64 fail. All failures in CPU flash with built-in causal mask and non-positive scale. No unsupported cases. Default dispatch independently confirmed. Explicit equivalent boolean mask is a passing control. Existing https://github.com/pytorch/pytorch/issues/207054 (2026-11-29) describes the same failure and workaround. Reject novelty. Main kernel source inspected blob 00eafe0a7af1a5f596df12ff4e11ccb2c66bf390, but not executed; no claim of current main status.

## Cross entropy
432 configurations of float32/float64, scalar/spatial labels, index/ignore/soft targets, class weights including zero, label smoothing 0/0.2/1, reduction none/sum/mean, logit scale 1/50. Independent NumPy stable log-softmax and analytic gradient, mean denominators appropriate for target kind, nonzero normalization. 432 pass, 0 fail. Tolerance 3e-5 float32, 1e-12 float64.

## Disposition
7,976 configuration-step/backend comparisons, 7,216 pass, 760 fail (all observed failure families already reported). Different configurations are not necessarily independent scientific samples. No new claim or PR. Next high-leverage test: a genuinely distinct invariant, not more reproductions of either documented defect. Local results not current-release qualification.
