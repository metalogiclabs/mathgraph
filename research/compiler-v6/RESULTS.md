# V6 qualification · 29 December 2026

[Protocol and assumptions](README.md) · [Minimum proof](Fit.lean) · [Native collection](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986) · [Corrected audit](https://github.com/metalogiclabs/mathgraph/actions/runs/52490219867) · [Disagreement replay](https://github.com/metalogiclabs/mathgraph/actions/runs/52490364711)

Lean verified the minimum of five internal tests and four worst-case questions over the five supplied fields. The comparison control is the frozen one-question rule from V5. The negative control fails historical sufficiency in four of 32 contexts. The historical label is the exact cheaper aggregate, with no tolerance. This is an empirical target, not an individual graph oracle.

## Mixed reuse

Seconds including shared build and projected execution. Cold includes one new fit and Lean check on every worker. Warm includes dispatch and loading. The same choices were frozen before either cohort was drawn.

| Draw | CPU | Compiler | Different choices | One question | V6 warm | V6 cold |
|---|---|---|---:|---:|---:|---:|
| 0 | Arm | Clang | 0 | 2163.4603 | 2163.4605 | 2172.1856 |
| 0 | Arm | GCC | 0 | 2890.9378 | 2890.9381 | 2899.9964 |
| 0 | x86-64 | Clang | 25 | 1072.5920 | 1066.6765 | 1074.4230 |
| 0 | x86-64 | GCC | 38 | 1580.0330 | 1572.0371 | 1579.8395 |
| 1 | Arm | Clang | 0 | 2493.6659 | 2493.6662 | 2502.4065 |
| 1 | Arm | GCC | 0 | 3317.0152 | 3317.0155 | 3325.4818 |
| 1 | x86-64 | Clang | 25 | 1645.2045 | 1636.8141 | 1645.8199 |
| 1 | x86-64 | GCC | 39 | 1272.5026 | 1266.2017 | 1273.2514 |

Across 800 decisions V6 funds 273 searches and the one-question rule funds 400. All 127 disagreements are x86 bypasses. Pooled seconds were 16435.41135 for the baseline, 16406.80972 warm and 16473.40408 cold. In 126 of those 127 searches the pilot chose the direct code anyway. In the remaining x86 Clang case a faster variant saved an estimated 0.321 seconds, less than its search cost. Thus all 127 bypasses saved time before shared policy setup. This count is specific to the mixed trial. In the uniform 1B diagnostic, 342 of 350 differences favored V6 and eight favored the simple rule.

The 28.60 seconds saved by an already verified policy fall short of the 66.59 seconds to rebuild and verify it eight times. At these same rates the pooled cost breaks even during the third equivalent batch if workers reuse the proof and policy while the workloads still require fresh builds and profiling. This is a conditional extrapolation. Identical jobs could cache their chosen schedules as well.

## Counted trial

One billion positions per method on one Haar kernel per worker. The choices differ on x86 and agree on Arm. Times include setup, with the whole proof price charged again in the standalone cold column. Avoid adding these to the primary totals.

| Draw | CPU | Compiler | Different choices | One question | V6 warm | V6 cold |
|---|---|---|---:|---:|---:|---:|
| 0 | Arm | Clang | 0 | 6.4168 | 6.4169 | 15.1420 |
| 0 | Arm | GCC | 0 | 7.8601 | 7.8602 | 16.9184 |
| 0 | x86-64 | Clang | 1 | 4.3707 | 4.1588 | 11.9053 |
| 0 | x86-64 | GCC | 1 | 3.3309 | 3.1396 | 10.9420 |
| 1 | Arm | Clang | 0 | 5.8588 | 5.8588 | 14.5991 |
| 1 | Arm | GCC | 0 | 9.5094 | 9.5095 | 17.9759 |
| 1 | x86-64 | Clang | 1 | 3.8418 | 3.5607 | 12.5665 |
| 1 | x86-64 | GCC | 1 | 1.7712 | 1.6126 | 8.6623 |

One question took 42.960 seconds, warm V6 took 42.117 and cold V6 took 108.711. Two repeated image batches per worker do not establish deployment throughput.

## Audit trail

The first native jobs finished timing and sealed the receipts. Their scorer then rejected distinct AV1 shapes that shared input width. The repair checks both widths and the full coefficient graph. It regenerated both draws with the original seed, verified their hashes and all 32 logged receipt hashes, and scored the original measurements. No timing rerun, redraw or policy change. Independent Python replay recovered the JavaScript mixed and counted totals within 10 ns per worker. These are paired CI estimates without a population confidence bound. The two cohorts use separate inputs and the same operator.

## Native artifacts

- [v6-1-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18132220533) sha256:577f7a686ed033d76867ef1cf2a18efb7d4ab4ee981623b3c1b850a1f75c58d5
- [v6-1-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18132195468) sha256:290a10a315556ca447912e73f483d4d390dc60b9029c35593246ce0ffeb44a18
- [v6-0-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18131871563) sha256:86152026c13e06110f6d3b59a0875074d85f0175c2286610f2860ff509a4cd85
- [v6-1-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18131527227) sha256:341b62ca4aed2c5e9226e1a52e4b894196d0a94e25cded01112f30b97ff6dda8
- [v6-0-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18130528666) sha256:0045b2cf16055b1380358e486e14adc911b5cf843dcf0d14b201a4a428b49ed4
- [v6-0-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18129999788) sha256:d4a712ea3592beda18e29967b085dc93199188511cef4cca67c4f6e80471b4df
- [v6-0-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18129854887) sha256:159648483d7bad54478a7684d6ed3f9439751aee0bdfc92cdb39410213e0bd09
- [v6-1-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986/artifacts/18129479964) sha256:03ef8756b6c5b16f2e06b9ebc19334fda51baaaf0d999381ef8718818c3ca89c

## Sealed measurement replay

Stats columns in seconds are direct, full search, one question, warm and cold V6. Summary columns show disagreements, how many retained direct, bypass wins, seconds avoided before gate overhead and total search fees for those disagreements. Verified columns are one question, warm and cold V6.

```
draw fe79acd768e493b4 0 229165e30fa6c0038ed3e4c4b819119720317cdf5d6f790d30ca420d0755f44e
data receipts/v6-0-ubuntu-24.04-arm-clang++
verified true clang++ 8725101328
stats mixed fund 50 50 disagree 0 0 0 seconds 2274.94338437 2174.70789874 2163.46026442 2163.46054627 2172.18564760 vsRuleColdWarm 0.9959831 0.9999999
stats h0 fund 0 0 disagree 0 0 0 seconds 13.49036884 38.29050195 13.49042402 13.49054540 22.21564672 vsRuleColdWarm 0.6072488 0.9999910
stats h1 fund 0 0 disagree 0 0 0 seconds 103.58064377 122.89249460 103.58065809 103.58071964 112.30582097 vsRuleColdWarm 0.9223089 0.9999994
stats h2 fund 100 100 disagree 0 0 0 seconds 922.58314316 892.00151865 892.00153046 892.00166429 900.72676561 vsRuleColdWarm 0.9903131 0.9999998
stats h3 fund 100 100 disagree 0 0 0 seconds 9112.60813706 8583.09175912 8583.09177120 8583.09185983 8591.81696116 vsRuleColdWarm 0.9989845 1.0000000
stats counted fund 1 1 disagree 0 0 0 seconds 6.39561283 6.41682225 6.41682239 6.41685275 15.14195407 vsRuleColdWarm 0.4237777 0.9999953
data receipts/v6-0-ubuntu-24.04-arm-g++
verified true g++ 9058274642
stats mixed fund 50 50 disagree 0 0 0 seconds 3101.61476676 2902.42455241 2890.93784089 2890.93812590 2899.99640054 vsRuleColdWarm 0.9968764 0.9999999
stats h0 fund 0 0 disagree 0 0 0 seconds 13.36809565 39.59632334 13.36815511 13.36829635 22.42657099 vsRuleColdWarm 0.5960856 0.9999894
stats h1 fund 0 0 disagree 0 0 0 seconds 131.56004688 149.85323182 131.56006117 131.56013375 140.61840839 vsRuleColdWarm 0.9355821 0.9999994
stats h2 fund 100 100 disagree 0 0 0 seconds 1206.03233082 1152.18876343 1152.18877534 1152.18890434 1161.24717898 vsRuleColdWarm 0.9921994 0.9999999
stats h3 fund 100 100 disagree 0 0 0 seconds 11950.75517018 11175.54407960 11175.54409156 11175.54420480 11184.60247944 vsRuleColdWarm 0.9991901 1.0000000
stats counted fund 1 1 disagree 0 0 0 seconds 8.93369522 7.86014054 7.86014068 7.86017369 16.91844833 vsRuleColdWarm 0.4645899 0.9999958
data receipts/v6-0-ubuntu-latest-clang++
verified false clang++ 7746449999
stats mixed fund 25 50 disagree 25 25 0 seconds 1060.97015301 1084.40122635 1072.59203662 1066.67651214 1074.42296214 vsRuleColdWarm 0.9982959 1.0055458
stats h0 fund 0 0 disagree 0 0 0 seconds 13.82784481 37.56522934 13.82791820 13.82808243 21.57453243 vsRuleColdWarm 0.6409371 0.9999881
stats h1 fund 0 0 disagree 0 0 0 seconds 56.26856896 79.95674655 56.26857851 56.26864026 64.01509026 vsRuleColdWarm 0.8789893 0.9999989
stats h2 fund 0 100 disagree 100 99 1 seconds 442.09333398 465.33417575 465.33418447 442.09353759 449.83998759 vsRuleColdWarm 1.0344438 1.0525695
stats h3 fund 100 100 disagree 0 0 0 seconds 4300.34098413 4319.10846774 4319.10847481 4319.10857586 4326.85502586 vsRuleColdWarm 0.9982097 1.0000000
stats counted fund 0 1 disagree 1 1 0 seconds 4.15880842 4.37065624 4.37065635 4.15883188 11.90528188 vsRuleColdWarm 0.3671191 1.0509336
data receipts/v6-0-ubuntu-latest-g++
verified false g++ 7802373082
stats mixed fund 12 50 disagree 38 38 0 seconds 1589.54398641 1589.35918024 1580.03300375 1572.03712797 1579.83950105 vsRuleColdWarm 1.0001225 1.0050863
stats h0 fund 0 0 disagree 0 0 0 seconds 11.59538668 31.16220413 11.59544863 11.59564164 19.39801473 vsRuleColdWarm 0.5977647 0.9999834
stats h1 fund 0 0 disagree 0 0 0 seconds 78.44600982 97.52318695 78.44602027 78.44609445 86.24846753 vsRuleColdWarm 0.9095352 0.9999991
stats h2 fund 25 100 disagree 75 75 0 seconds 686.17894744 700.80484894 700.80485896 685.74815164 693.55052472 vsRuleColdWarm 1.0104597 1.0219566
stats h3 fund 25 100 disagree 75 75 0 seconds 6763.50832366 6733.62146881 6733.62147614 6718.56463618 6726.36700926 vsRuleColdWarm 1.0010785 1.0022411
stats counted fund 0 1 disagree 1 1 0 seconds 3.13956858 3.33087431 3.33087443 3.13959812 10.94197120 vsRuleColdWarm 0.3044126 1.0609238
draw fe79acd768e493b4 1 a2f47848a882bbf380c5c976b46dc8566df5be86cad15ba48e0abe31f2b5c2f5
data receipts/v6-1-ubuntu-24.04-arm-clang++
verified true clang++ 8740272933
stats mixed fund 50 50 disagree 0 0 0 seconds 2653.58817834 2505.63802360 2493.66593664 2493.66621212 2502.40648505 vsRuleColdWarm 0.9965071 0.9999999
stats h0 fund 0 0 disagree 0 0 0 seconds 13.03850039 38.42504398 13.03855393 13.03867677 21.77894970 vsRuleColdWarm 0.5986769 0.9999906
stats h1 fund 0 0 disagree 0 0 0 seconds 115.63818426 134.73970826 115.63819820 115.63828357 124.37855651 vsRuleColdWarm 0.9297278 0.9999993
stats h2 fund 100 100 disagree 0 0 0 seconds 1048.36258306 1010.32756532 1010.32758667 1010.32770130 1019.06797424 vsRuleColdWarm 0.9914232 0.9999999
stats h3 fund 100 100 disagree 0 0 0 seconds 10375.60657110 9766.20613587 9766.20614807 9766.20623286 9774.94650579 vsRuleColdWarm 0.9991058 1.0000000
stats counted fund 1 1 disagree 0 0 0 seconds 6.63700037 5.85877402 5.85877416 5.85880951 14.59908244 vsRuleColdWarm 0.4013111 0.9999940
data receipts/v6-1-ubuntu-24.04-arm-g++
verified true g++ 8466349868
stats mixed fund 50 50 disagree 0 0 0 seconds 3569.24818042 3328.95466957 3317.01515114 3317.01546006 3325.48180993 vsRuleColdWarm 0.9974540 0.9999999
stats h0 fund 0 0 disagree 0 0 0 seconds 14.72512027 41.99847666 14.72517468 14.72532638 23.19167625 vsRuleColdWarm 0.6349336 0.9999897
stats h1 fund 0 0 disagree 0 0 0 seconds 147.75869663 166.09175904 147.75871060 147.75883198 156.22518184 vsRuleColdWarm 0.9458060 0.9999992
stats h2 fund 100 100 disagree 0 0 0 seconds 1357.15484531 1294.21250795 1294.21251971 1294.21273919 1302.67908906 vsRuleColdWarm 0.9935006 0.9999998
stats h3 fund 100 100 disagree 0 0 0 seconds 13451.11633212 12575.41999696 12575.42000885 12575.42013302 12583.88648289 vsRuleColdWarm 0.9993272 1.0000000
stats counted fund 1 1 disagree 0 0 0 seconds 15.03095642 9.50942664 9.50942679 9.50950166 17.97585153 vsRuleColdWarm 0.5290112 0.9999921
data receipts/v6-1-ubuntu-latest-clang++
verified false clang++ 9005797426
stats mixed fund 25 50 disagree 25 25 0 seconds 1626.60757810 1664.29902005 1645.20454460 1636.81406896 1645.81986638 vsRuleColdWarm 0.9996261 1.0051261
stats h0 fund 0 0 disagree 0 0 0 seconds 31.80164027 68.20121500 31.80170092 31.80191423 40.80771165 vsRuleColdWarm 0.7793062 0.9999933
stats h1 fund 0 0 disagree 0 0 0 seconds 95.98703705 131.82985159 95.98704975 95.98715275 104.99295017 vsRuleColdWarm 0.9142238 0.9999989
stats h2 fund 0 100 disagree 100 93 7 seconds 679.49064423 710.27200247 710.27201434 679.49089601 688.49669343 vsRuleColdWarm 1.0316273 1.0453003
stats h3 fund 100 100 disagree 0 0 0 seconds 6514.52671601 6494.69351126 6494.69352134 6494.69369042 6503.69948784 vsRuleColdWarm 0.9986153 1.0000000
stats counted fund 0 1 disagree 1 1 0 seconds 3.56065464 3.84179763 3.84179776 3.56070277 12.56650020 vsRuleColdWarm 0.3057174 1.0789437
data receipts/v6-1-ubuntu-latest-g++
verified false g++ 7049732220
stats mixed fund 11 50 disagree 39 39 0 seconds 1387.56385967 1279.31306212 1272.50257173 1266.20167074 1273.25140296 vsRuleColdWarm 0.9994119 1.0049762
stats h0 fund 0 0 disagree 0 0 0 seconds 10.73104220 27.64773586 10.73112078 10.73133355 17.78106577 vsRuleColdWarm 0.6035139 0.9999802
stats h1 fund 0 0 disagree 0 0 0 seconds 69.05263467 80.59841518 69.05264507 69.05271099 76.10244321 vsRuleColdWarm 0.9073644 0.9999990
stats h2 fund 25 100 disagree 75 75 0 seconds 599.24892983 561.96822719 561.96823606 549.88599676 556.93572898 vsRuleColdWarm 1.0090361 1.0219723
stats h3 fund 25 100 disagree 75 75 0 seconds 5901.21188149 5375.66634731 5375.66635445 5363.58396038 5370.63369260 vsRuleColdWarm 1.0009371 1.0022527
stats counted fund 0 1 disagree 1 1 0 seconds 1.61256068 1.77120415 1.77120424 1.61258697 8.66231919 vsRuleColdWarm 0.2044723 1.0983620
summary v6-0-ubuntu-24.04-arm-clang++ mixed 0 0 0 0.0 0.0
verified v6-0-ubuntu-24.04-arm-clang++ mixed 2163.4602644 2163.4605463 2172.1856476
summary v6-0-ubuntu-24.04-arm-clang++ counted 0 0 0 0.0 0.0
verified v6-0-ubuntu-24.04-arm-clang++ counted 6.4168224 6.4168527 15.1419541
summary v6-0-ubuntu-24.04-arm-g++ mixed 0 0 0 0.0 0.0
verified v6-0-ubuntu-24.04-arm-g++ mixed 2890.9378409 2890.9381259 2899.9964005
summary v6-0-ubuntu-24.04-arm-g++ counted 0 0 0 0.0 0.0
verified v6-0-ubuntu-24.04-arm-g++ counted 7.8601407 7.8601737 16.9184483
summary v6-0-ubuntu-latest-clang++ mixed 25 24 25 5.915960115375 6.236516756
verified v6-0-ubuntu-latest-clang++ mixed 1072.5920366 1066.6765121 1074.4229621
summary v6-0-ubuntu-latest-clang++ counted 1 1 1 0.211646745 0.211646745
verified v6-0-ubuntu-latest-clang++ counted 4.3706563 4.1588319 11.9052819
summary v6-0-ubuntu-latest-g++ mixed 38 38 38 7.996254631 7.996254631
verified v6-0-ubuntu-latest-g++ mixed 1580.0330037 1572.037128 1579.8395011
summary v6-0-ubuntu-latest-g++ counted 1 1 1 0.191057664 0.191057664
verified v6-0-ubuntu-latest-g++ counted 3.3308744 3.1395981 10.9419712
summary v6-1-ubuntu-24.04-arm-clang++ mixed 0 0 0 0.0 0.0
verified v6-1-ubuntu-24.04-arm-clang++ mixed 2493.6659366 2493.6662121 2502.4064851
summary v6-1-ubuntu-24.04-arm-clang++ counted 0 0 0 0.0 0.0
verified v6-1-ubuntu-24.04-arm-clang++ counted 5.8587742 5.8588095 14.5990824
summary v6-1-ubuntu-24.04-arm-g++ mixed 0 0 0 0.0 0.0
verified v6-1-ubuntu-24.04-arm-g++ mixed 3317.0151511 3317.0154601 3325.4818099
summary v6-1-ubuntu-24.04-arm-g++ counted 0 0 0 0.0 0.0
verified v6-1-ubuntu-24.04-arm-g++ counted 9.5094268 9.5095017 17.9758515
summary v6-1-ubuntu-latest-clang++ mixed 25 25 25 8.390884866 8.390884866
verified v6-1-ubuntu-latest-clang++ mixed 1645.2045446 1636.814069 1645.8198664
summary v6-1-ubuntu-latest-clang++ counted 1 1 1 0.280873844 0.280873844
verified v6-1-ubuntu-latest-clang++ counted 3.8417978 3.5607028 12.5665002
summary v6-1-ubuntu-latest-g++ mixed 39 39 39 6.301292345 6.301292345
verified v6-1-ubuntu-latest-g++ mixed 1272.5025717 1266.2016707 1273.251403
summary v6-1-ubuntu-latest-g++ counted 1 1 1 0.158447424 0.158447424
verified v6-1-ubuntu-latest-g++ counted 1.7712042 1.612587 8.6623192
```
