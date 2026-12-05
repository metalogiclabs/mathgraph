# SciPy Mann–Whitney U: isolated MathGraph audit

Status: locally warranted counterexample; upstream-build qualification pending.
Pinned upstream main: 6f9fede65849b39db0dc2526a640e44b2fa08e2c
Merge: 48243f6e46cbf2224a2af49bab1be6cd35318733; PR https://github.com/scipy/scipy/pull/26237.
Parent ed692985700b2fe050aeae278676f52fa5602549; known float32 issue https://github.com/scipy/scipy/issues/24777.
No matching permutation/negative U counterexample found in inspected discussions; priority provisional.

The two samples are identical up to permutation. For x=arange(50000,float32) and y=[47500.5], exact U=2499 and exact one-sided p=2500/50001. The merged arithmetic transplanted into local SciPy 1.17.0 / NumPy 2.3.5 returned U=2528 or 2464 and crossed p=.05. With y=[50000] it returned U=32 or -32; the latter exact test raised IndexError. Parent replay returned zero in both complete-separation cases.

Candidate: accumulate doubled centered ranks as signed int32. Under n=n1+n2<=2**20, pooled half-integer ranks are representable in float32. Terms lie between 1-n1 and 2*n-n1-1. For the direct path the absolute sums fit int32. Otherwise d=1024*q+r, 0<=r<1024. The quotient sum is bounded between -2**30-2**20 and 2**30, and the remainder sum is below 2**30. Carry normalization gives exact 2U; round once to float32 (explicit midpoint correction). This proof assumes correctly computed ranks and normal integer and floating conversion semantics. Other dtypes, MArray and larger inputs retain upstream behavior. U2 subtraction and exact-test use of a rounded U at very large statistics remain separate residuals; no universal p-value guarantee.

Local evidence: 1858/1858 correctly rounded U statistics versus 1386/1858 merged, 1846/1858 prior rank-difference candidate; all original and focused exact counterexamples pass. CPU Torch and JAX x64 on: 78/78 each. JAX x64 off: isolated kernel 96/96, 571680 rounding checks, full API 36/36 small cases; larger full API fails in existing z denominator integer conversion. No claim of GPU, MArray, or full upstream execution until CI completes.

This is a standalone research branch, not intended for merge into MathGraph main. GitHub Actions attempts the exact upstream source build and runs baseline plus candidate (only a Python module is changed). This is AI-assisted research: ChatGPT designed, wrote and executed local experiments and generated this harness. Under SciPy's AI policy (https://scipy.github.io/devdocs/dev/conduct/ai_policy.html), humans must review code and submit their own communication. Nothing has been submitted to SciPy.
