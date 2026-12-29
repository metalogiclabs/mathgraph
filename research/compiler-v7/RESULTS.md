# V7 qualification · 29 December 2026

[Method and scope](README.md) · [Lean proof](Reuse.lean) · [Native measurements](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638) · [Successful independent replay](https://github.com/metalogiclabs/mathgraph/actions/runs/52498161675)

## Decision

Both panels favored semantic reuse over both specialization controls in pooled measured time, even charging V7 the full Lean invocation per worker. All eight workers favored the generic loop. For these short revision lifetimes, keep generic execution available. Cold V7 beat the whole-graph cache on 5/8 workers and the literal-row cache on 8/8. These are single-run CI observations with different hosts. No claim of statistical significance, novelty of caching or universal speedup.

## Costs in seconds

| Panel | CPU | Compiler | Whole graph | Literal rows | V7 warm | V7 cold | Generic |
|---|---|---|---:|---:|---:|---:|---:|
| 0 | Arm | Clang | 6.8903 | 7.1040 | 6.2951 | 6.9755 | 1.6629 |
| 0 | Arm | GCC | 8.0064 | 6.0990 | 4.6502 | 5.2931 | 1.5046 |
| 0 | x86-64 | Clang | 5.5081 | 6.4881 | 5.2670 | 5.7587 | 0.9106 |
| 0 | x86-64 | GCC | 6.2126 | 5.2368 | 4.4842 | 5.0456 | 1.9522 |
| 1 | Arm | Clang | 7.9872 | 7.8986 | 6.7619 | 7.4550 | 2.6383 |
| 1 | Arm | GCC | 9.7951 | 6.5399 | 5.3076 | 5.9548 | 2.4991 |
| 1 | x86-64 | Clang | 8.2911 | 9.0163 | 7.7185 | 8.4697 | 2.7422 |
| 1 | x86-64 | GCC | 7.0854 | 5.7774 | 4.3926 | 4.9913 | 1.1634 |
| Both | All | All | 59.7763 | 54.1602 | 44.8771 | 49.9437 | 15.0732 |

Total V7 time consists of 7.246 s for the common host, 33.561 s for preparation including native compilation, 4.070 s running and 5.067 s checking the theorem. Generic execution alone took 7.705 s, but preparation took just 0.122 s. V7's 1.197× and 1.084× pooled cold ratios versus the two caching controls came from reducing setup work. Generic achieved 3.31× V7 cold throughput.

## What actually changed

The panels have 1,408 requested row occurrences apiece, repeated independently on four worker configurations each. Panel 0 required 159 mathematical rows and 286 native entries rather than 414 literal entries. Panel 1 needed 152 and 273 rather than 397. These counts are per panel cache, never pooled across processors for actual reuse. The two panels' 559 native entries versus 811 literal entries avoid 252 entries, or 31.1%. Repeating, permuting, splitting equivalent rectangles, reverting and restoring the original native context added no V7 facts. The -O2 transition required native entries but no new mathematical checks. A one-feature change needed at most one new row.

| Request group | Whole | Literal | V7 | Generic |
|---|---:|---:|---:|---:|
| Initial and adjacent blocks | 21.9080 | 18.3218 | 18.4762 | 2.1397 |
| Single-feature edits | 14.3083 | 8.6757 | 8.4491 | 1.4248 |
| Permutations and rewrites | 7.8958 | 9.9396 | 0.7596 | 1.4214 |
| Level changes and restoration | 7.6726 | 9.2258 | 9.1929 | 1.4226 |
| Repeats and reversions | 0.7459 | 0.7516 | 0.7537 | 1.4190 |

Group totals exclude the common host and theorem check. The permutation and rewrite group accounts for 9.18 s of the 9.28 s difference between warm V7 and literal rows. This is attribution within the measured sequence, not a replay with those requests removed. A cache already canonicalizing individual rows would recognize the same mathematical identities. There is no demonstrated gain over such a cache.

## Evidence boundary

The native jobs are red because their original post-timing Node digest verifier was off by one column. Native comparisons against the NumPy oracle had passed and the timing files were already sealed. The corrected Node implementation reproduced both image output digests, verified independent dense coefficient cache counts and matched the separate Python accounting. Hashes and the original seed are preserved. No measurements were redrawn. No external operator or recorded deployment history.

- [v7-1-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18135735030) sha256:e1c69487b8ada70c2312fc6ef37a36e1de5d72a8080e58edeee596d7af51ded7
- [v7-1-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18135571076) sha256:fdb7ca8f8dbfe306b6279e68566cff5875d3f556622fbfa647bb24c39a908053
- [v7-0-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18135341244) sha256:cd8836f0b2696284cd9d84fecccf29dd21fb36364107604f6595dc8f0abdcdff
- [v7-0-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18135180878) sha256:9bb024cdc0b241f242020da7f8852c8e170f722200187002551ba06305407be9
- [v7-1-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18134756575) sha256:dbcae4154974056f2c658716fa4d96fdf6ec6f3a56a02e5b27a03b76c33c9d6c
- [v7-0-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18134172480) sha256:8daaa625f6312f790af53bab13a9024ec9f3f8908de80428358f61d0854bba42
- [v7-1-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18133868671) sha256:95ab474c94c92d696fb5ab2acb01d4c5f20a9b2378d1664c4cf1f681aa42aa8e
- [v7-0-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638/artifacts/18133284963) sha256:d5f03235453fc94277f2f127a4a43e885b694f187b47896d0a243ed08feb7cc2

## Audit excerpts

Verified rows after each draw list requests, distinct mathematical rows, native entries, literal entries, whole graphs and the output digest. Each timing line reports host and proof ns then preparation ns, invocation ns and build count for whole, literal, V7 and generic in order. The final eight verified lines are independent totals in seconds, with cold V7 last.

```
draw e377fbc3a26b1c75 0 8 a0b9a55828a857b1837d612b28605a6bc91628ddf3924636ddfea6e1369df979
data receipts/v7-0-ubuntu-24.04-arm-clang++
verified 88 159 286 414 56 7d65033e8cf4adb348d98e72c528a713a8ce294261fe95181c1394665d88fccc
stats all seconds 6.890342 7.104004 6.295056 1.662895 coldV7 6.975457
timing 341105621 680401169 5961077069 588159008 56 6203475818 559422494 56 5394189610 559760652 48 18269401 1303520115 0
stats original seconds 2.767167 2.642743 3.039176 0.361313 coldV7 3.039176
stats edits seconds 1.779882 1.396342 1.397528 0.240485 coldV7 1.397528
stats aliases seconds 0.950696 1.307497 0.105088 0.240313 coldV7 0.105088
stats contract seconds 0.942306 1.312673 1.308296 0.240005 coldV7 1.308296
stats repeat seconds 0.109185 0.103643 0.103862 0.239674 coldV7 0.103862
data receipts/v7-0-ubuntu-24.04-arm-g++
verified 88 159 286 414 56 7d65033e8cf4adb348d98e72c528a713a8ce294261fe95181c1394665d88fccc
stats all seconds 8.006425 6.099009 4.650164 1.504580 coldV7 5.293093
timing 128223036 642928632 6939126218 939076159 56 5100314219 870471963 56 3650474123 871467001 48 17667242 1358689552 0
stats original seconds 3.170805 2.258550 2.080168 0.376283 coldV7 2.080168
stats edits seconds 2.125140 0.839658 0.872267 0.250201 coldV7 0.872267
stats aliases seconds 1.141172 1.470306 0.160714 0.250187 coldV7 0.160714
stats contract seconds 1.268747 1.242980 1.249209 0.249918 coldV7 1.249209
stats repeat seconds 0.172339 0.159292 0.159584 0.249769 coldV7 0.159584
data receipts/v7-0-ubuntu-latest-clang++
verified 88 159 286 414 56 7d65033e8cf4adb348d98e72c528a713a8ce294261fe95181c1394665d88fccc
stats all seconds 5.508119 6.488076 5.267007 0.910617 coldV7 5.758672
timing 486962191 491665052 4883219243 137937676 56 5806498843 194614516 56 4584785005 195259932 48 10181889 413472668 0
stats original seconds 2.182282 2.451723 2.444204 0.115877 coldV7 2.444204
stats edits seconds 1.381726 1.271344 1.216579 0.077411 coldV7 1.216579
stats aliases seconds 0.710826 1.191548 0.037871 0.077074 coldV7 0.037871
stats contract seconds 0.720144 1.050015 1.044931 0.076819 coldV7 1.044931
stats repeat seconds 0.026179 0.036484 0.036460 0.076473 coldV7 0.036460
data receipts/v7-0-ubuntu-latest-g++
verified 88 159 286 414 56 7d65033e8cf4adb348d98e72c528a713a8ce294261fe95181c1394665d88fccc
stats all seconds 6.212640 5.236780 4.484217 1.952179 coldV7 5.045587
timing 1168882552 561369189 4738079762 305677505 56 3655292925 412604863 56 2902201633 413133222 48 12672202 770624553 0
stats original seconds 2.117333 1.527335 1.642308 0.214321 coldV7 1.642308
stats edits seconds 1.347681 0.618414 0.623427 0.143233 coldV7 0.623427
stats aliases seconds 0.839964 0.944141 0.077727 0.142746 coldV7 0.077727
stats contract seconds 0.682630 0.902201 0.895922 0.142159 coldV7 0.895922
stats repeat seconds 0.056149 0.075806 0.075951 0.140838 coldV7 0.075951
draw e377fbc3a26b1c75 1 8 44f7f575f69c850795707a84939afaaa7d8f1269c9be8e8085eae82b7ef62378
data receipts/v7-1-ubuntu-24.04-arm-clang++
verified 88 152 273 397 56 a0016d8d2710ea932e7f49c96490f2f83f83c864204e229753a10469037b0ece
stats all seconds 7.987212 7.898614 6.761946 2.638297 coldV7 7.455002
timing 1394592534 693055998 5970965594 621654066 56 5992120101 511901266 55 4854399001 512954076 47 17078271 1226625953 0
stats original seconds 2.721683 2.590073 2.621263 0.339944 coldV7 2.621263
stats edits seconds 1.827609 1.304097 1.302383 0.226248 coldV7 1.302383
stats aliases seconds 0.971977 1.266395 0.096230 0.225684 coldV7 0.096230
stats contract seconds 0.956640 1.248245 1.251851 0.226108 coldV7 1.251851
stats repeat seconds 0.114711 0.095211 0.095627 0.225721 coldV7 0.095627
data receipts/v7-1-ubuntu-24.04-arm-g++
verified 88 152 273 397 56 a0016d8d2710ea932e7f49c96490f2f83f83c864204e229753a10469037b0ece
stats all seconds 9.795141 6.539920 5.307643 2.499090 coldV7 5.954806
timing 1209580137 647162391 7722635238 862925433 56 4547443074 782896342 55 3314496407 783566706 47 17147242 1272362428 0
stats original seconds 3.587927 1.982764 1.980359 0.352368 coldV7 1.980359
stats edits seconds 2.235748 0.898357 0.724410 0.234348 coldV7 0.724410
stats aliases seconds 1.503163 1.202838 0.143708 0.233773 coldV7 0.143708
stats contract seconds 1.101255 1.102263 1.105073 0.234603 coldV7 1.105073
stats repeat seconds 0.157468 0.144117 0.144513 0.234418 coldV7 0.144513
data receipts/v7-1-ubuntu-latest-clang++
verified 88 152 273 397 56 a0016d8d2710ea932e7f49c96490f2f83f83c864204e229753a10469037b0ece
stats all seconds 8.291062 9.016311 7.718468 2.742208 coldV7 8.469710
timing 2023059855 751241604 5947066800 320935148 56 6628867728 364383423 55 5328499821 366908713 47 16321895 702825786 0
stats original seconds 2.639369 2.792504 2.807716 0.196647 coldV7 2.807716
stats edits seconds 1.752592 1.367730 1.373481 0.130813 coldV7 1.373481
stats aliases seconds 0.912537 1.394225 0.069443 0.130288 coldV7 0.069443
stats contract seconds 0.904025 1.370360 1.375667 0.131074 coldV7 1.375667
stats repeat seconds 0.059478 0.068432 0.069102 0.130326 coldV7 0.069102
data receipts/v7-1-ubuntu-latest-g++
verified 88 152 273 397 56 a0016d8d2710ea932e7f49c96490f2f83f83c864204e229753a10469037b0ece
stats all seconds 7.085377 5.777445 4.392585 1.163358 coldV7 4.991341
timing 493260743 598756562 6322512662 269603471 56 4916952924 367231035 55 3532408258 366915643 47 13040533 657056756 0
stats original seconds 2.721452 2.076141 1.861003 0.182986 coldV7 1.861003
stats edits seconds 1.857954 0.979769 0.938989 0.122036 coldV7 0.938989
stats aliases seconds 0.865493 1.162668 0.068837 0.121372 coldV7 0.068837
stats contract seconds 1.096849 0.997029 0.961930 0.121953 coldV7 0.961930
stats repeat seconds 0.050368 0.068577 0.068566 0.121751 coldV7 0.068566
verified v7-0-ubuntu-24.04-arm-clang++ 6.890342 7.104004 6.295056 1.662895 6.975457
verified v7-0-ubuntu-24.04-arm-g++ 8.006425 6.099009 4.650164 1.50458 5.293093
verified v7-0-ubuntu-latest-clang++ 5.508119 6.488076 5.267007 0.910617 5.758672
verified v7-0-ubuntu-latest-g++ 6.21264 5.23678 4.484217 1.952179 5.045587
verified v7-1-ubuntu-24.04-arm-clang++ 7.987212 7.898614 6.761946 2.638297 7.455002
verified v7-1-ubuntu-24.04-arm-g++ 9.795141 6.53992 5.307643 2.49909 5.954806
verified v7-1-ubuntu-latest-clang++ 8.291062 9.016311 7.718468 2.742208 8.46971
verified v7-1-ubuntu-latest-g++ 7.085377 5.777445 4.392585 1.163358 4.991341
```
