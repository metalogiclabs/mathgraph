# V8 qualification · 29 December 2026

[Protocol](README.md) · [Lifetime theorem](Life.lean) · [Concrete plans](Certified.lean) · [Native jobs](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720) · [Sealed replay](https://github.com/metalogiclabs/mathgraph/actions/runs/52500085056)

## Decision

All eight measured jobs finished sooner with cold V8 than with cached generic execution. Eager whole-graph specialization won overall. V8 won against neither eager specialization control when charged its full plan and proof cost in aggregate. Host timings are paired within jobs, with no population confidence bounds. They apply to these two panels and their deliberate lifetime distributions.

| Panel | Backend | Generic | Whole | Rows | V8 warm | V8 cold | Generic / cold |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | arm-clang | 19.3272 | 11.9879 | 11.7267 | 12.9343 | 14.1747 | 1.3635 |
| 0 | arm-gcc | 18.7945 | 14.0839 | 14.0129 | 15.5275 | 16.6870 | 1.1263 |
| 0 | x86-clang | 9.1417 | 4.5550 | 6.3771 | 6.5918 | 7.5729 | 1.2072 |
| 0 | x86-gcc | 11.5148 | 6.2892 | 8.1494 | 8.4526 | 9.7041 | 1.1866 |
| 1 | arm-clang | 8.9495 | 6.6302 | 6.2634 | 5.6571 | 6.8328 | 1.3098 |
| 1 | arm-gcc | 7.0956 | 7.1834 | 6.3609 | 5.5128 | 6.2757 | 1.1307 |
| 1 | x86-clang | 6.7952 | 4.8463 | 6.0267 | 4.7475 | 6.0469 | 1.1238 |
| 1 | x86-gcc | 7.9693 | 6.2960 | 6.9856 | 5.8264 | 6.9307 | 1.1499 |
| Total | All | 89.5879 | 61.8720 | 65.9026 | 65.2501 | 74.2248 | 1.2070 |

Seconds across workers are summed, not parallel wall-clock duration. Cold V8 saved 15.363 s, or 17.15% elapsed time, including 8.975 s of policy synthesis and Lean checks. Warm V8 saved 24.338 s. Cold ratios were 1.2210 and 1.1811 for panels 0 and 1. The 32 distinct blocks across four configurations produced 128 lifetimes, 1,856 visits and 7,784,628,224 measured positions per method. Outputs were checked against NumPy and Node reproduced the output digests.

## Why the gain occurred

| Visits per graph | Visits across workers | Generic seconds | V8 seconds |
|---|---:|---:|---:|
| 1–4 | 172 | 7.8172 | 7.8227 |
| 5–32 | 364 | 17.0957 | 18.1485 |
| 33–128 | 1,320 | 58.4881 | 33.0919 |

These rows include preparation, any discovery and measured execution, excluding shared host, initialization and policy setup. Long-lived requests dominate the benefit. The aggregate outcome would reverse if those long-lived visits were removed from the observed totals. That arithmetic is descriptive only. A different workload mix would require a new test.

The planner used 452 compute visits, 40 discovery visits and 1,364 remembered choices. 88 of 128 lifetimes ended before discovery. Independent replay found 22 of 40 promoted lifetimes cheaper than the paired generic arm before shared overhead. The pinned forecast was never changed. The other 18 promotions took longer than generic execution. The next decisive control is a prospective comparison against eager whole-graph compilation with a different application lifetime distribution.

## Proof and provenance

[Initial proof development](https://github.com/metalogiclabs/mathgraph/actions/runs/52499090810) failed on rewrite syntax. [Deployment checks](https://github.com/metalogiclabs/mathgraph/actions/runs/52499217501) passed before the draw. The [first workflow](https://github.com/metalogiclabs/mathgraph/actions/runs/52499570772) referenced V7's proof filename. The corrected run reused seed 613b17146e797926. The later existence corollary had a [distributivity proof error](https://github.com/metalogiclabs/mathgraph/actions/runs/52499831719) and then a [negative test log check failed](https://github.com/metalogiclabs/mathgraph/actions/runs/52499960190). The explicit witness subsequently passed. The first replay rejected the wrong delay but hit a diagnostic rendering limit. A [separate check](https://github.com/metalogiclabs/mathgraph/actions/runs/52500260821) directly compares the prices of four and 99 visits of waiting for the Arm Clang model. These are proof development checks, not new measurements.

## Artifacts and timing receipts

- [v8-0-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18136445425) sha256:262e4a65d89191bf92e2da775b83fd250f256483786a9152e5635646db1ad9fc
- [v8-0-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18136390628) sha256:97f46135ec2894fd59e4e1c6ba8cac7d218d9fe35a0ee61291cf5f39a569ceee
- [v8-1-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18135601489) sha256:d8e76b6b199ad001a37df541d442fb7d733b071ae198ce40cd8a2e119ecb8255
- [v8-0-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18135558235) sha256:b322a350d3b8a2d2b46def5780ef0d49d8ed6b89d7ce735e202d9b8405186fd6
- [v8-1-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18135172249) sha256:40a80d245d211192002977a4620014697b2427f760f89c4043039c67a2c90bea
- [v8-1-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18135063000) sha256:12f22ad1280e29d413b5a6624bfb893b15781c6cd85bc4932cb97124caff1e90
- [v8-0-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18134902567) sha256:c153ce35a7c1d56f30b4e985e9bcd065001970272837493af71b16d20a69492e
- [v8-1-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/artifacts/18134828270) sha256:cf06300d86273af680dad4e83f8565abc28993d0531d0c107ab3809d81b7faf2

For each job, verified lists the delay, visit count, action counts, selected programs in graph order (null means no purchase, 0 generic, 1 whole, 2 rows) and output digest. Stats use nanoseconds in table order, followed by cold and warm speedups versus generic. Group lines give visit counts then preparation plus execution ns. Timing lists host, planner and loading ns then initialization, preparation and invocation for each warm arm.

### [v8-0-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267309)

```
draw 613b17146e797926 0 [2, 3, 16, 1, 10, 3, 47, 89, 2, 30, 10, 1, 72, 1, 1, 15] 303 2caec2a4624a2ac90a1e64876e5a529b60d084ec80c31a42a93236cb0fcf31d0 9b407148ee8b3202f1d5f4259acf83934f541bc2ec2e2bbe3c603f794be14350
Model name:                              AMD EPYC 9V45 96-Core Processor
Ubuntu clang version 21.1.8 (6ubuntu1)
sealed x86-clang 303 238eda549296338b7954fa4f1dd7d9ae046ff7de43a89b90b0faeb0ed08524cd 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
verified x86-clang 8 303 {"compute":78,"discover":8,"remember":217} [null,null,1,null,1,null,1,1,null,1,1,null,1,null,null,1] 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
stats x86-clang ns 9141673054 4555016813 6377115792 6591795734 7572937219 ratios 1.2071502495840247 1.3868259003912877
group short 14 387947827 887401077 1469141836 387369206
group medium 81 2317994760 1028586566 1542292969 2632684202
group long 208 5678273493 1881623213 2608267738 2814295057
timing 757372727 981141485 47361 84247 26671563 8357544517 33230 1569763519 2227847337 40522 2528110418 3091592125 27181 1954729169 3879619296
```

### [v8-0-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267332)

```
draw 613b17146e797926 0 [2, 3, 16, 1, 10, 3, 47, 89, 2, 30, 10, 1, 72, 1, 1, 15] 303 2caec2a4624a2ac90a1e64876e5a529b60d084ec80c31a42a93236cb0fcf31d0 9b407148ee8b3202f1d5f4259acf83934f541bc2ec2e2bbe3c603f794be14350
Model name:                              Neoverse-N2
Ubuntu clang version 18.1.3 (1ubuntu1)
sealed arm-clang 303 428b96fc565a18a59905a39123923f9eedf75b6739375a6294c92c979a96c598 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
verified arm-clang 4 303 {"compute":46,"discover":8,"remember":249} [null,null,1,null,1,null,2,2,null,2,2,null,2,null,null,1] 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
stats arm-clang ns 19327199560 11987910198 11726671414 12934273536 14174712223 ratios 1.3634985498075602 1.4942624729720266
group short 14 806293458 1210947344 1568254769 806883689
group medium 81 4803634639 2651447006 2843918438 4053866836
group long 208 11928819448 6337160620 5526165234 6285107642
timing 1788306694 1240438687 82876 145321 56717359 17482030186 48534 1775542868 8424012102 26279 2491711084 7446627357 25799 2222614273 8923243894
```

### [v8-1-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267348)

```
draw 613b17146e797926 1 [1, 3, 122, 4, 2, 2, 2, 2, 1, 3, 10, 3, 1, 1, 2, 2] 161 a44b929508d9cda42d2f220e57e1345e0886806693bf5b502fc7827bc5550eb6 40c572772aaca002b301e375612ca8caea2086ed723b17b0b99d8ab6b9df82d5
Model name:                              AMD EPYC 7763 64-Core Processor
Ubuntu clang version 21.1.8 (6ubuntu1)
sealed x86-clang 161 0c5fc75e11e781509c10d291866e0596f5eca814be6535b3c7a005e6d4767709 bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
verified x86-clang 8 161 {"compute":45,"discover":2,"remember":114} [null,null,1,null,null,null,null,null,null,null,1,null,null,null,null,null] bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
stats x86-clang ns 6795230153 4846315963 6026710481 4747526487 6046922403 ratios 1.1237501823454439 1.4313201140861798
group short 29 1184461869 2026280286 2972085248 1184483979
group medium 10 400462365 261000015 331723611 648863339
group long 122 4631784195 1980510592 2144414032 2335644041
timing 578436324 1299395916 59220 85400 27836143 6188872286 88746 1828376345 2439414548 51266 2841967551 2606255340 39584 611106535 3557884824
```

### [v8-1-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267363)

```
draw 613b17146e797926 1 [1, 3, 122, 4, 2, 2, 2, 2, 1, 3, 10, 3, 1, 1, 2, 2] 161 a44b929508d9cda42d2f220e57e1345e0886806693bf5b502fc7827bc5550eb6 40c572772aaca002b301e375612ca8caea2086ed723b17b0b99d8ab6b9df82d5
Model name:                              AMD EPYC 9V74 80-Core Processor
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
sealed x86-gcc 161 f9d77b09d7c16a6fad1340ae710226dc3ff8cae56210e7178573b01b5bed5876 bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
verified x86-gcc 8 161 {"compute":45,"discover":2,"remember":114} [null,null,1,null,null,null,null,null,null,null,1,null,null,null,null,null] bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
stats x86-gcc ns 7969300467 6296047788 6985582075 5826442692 6930665405 ratios 1.1498607999818742 1.367781490057776
group short 29 1129543018 2280643245 2475652967 1129706600
group medium 10 380282608 276477705 322057829 699919548
group long 122 4427363447 1706867752 2155819654 1964719922
timing 2032021170 1104222713 48963 90224 22604899 5914584174 37916 2271429655 1992559047 30455 2344085751 2609444699 26489 634838728 3159507342
```

### [v8-1-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267367)

```
draw 613b17146e797926 1 [1, 3, 122, 4, 2, 2, 2, 2, 1, 3, 10, 3, 1, 1, 2, 2] 161 a44b929508d9cda42d2f220e57e1345e0886806693bf5b502fc7827bc5550eb6 40c572772aaca002b301e375612ca8caea2086ed723b17b0b99d8ab6b9df82d5
Model name:                              Neoverse-N2
Ubuntu clang version 18.1.3 (1ubuntu1)
sealed arm-clang 161 f3796a2265d5362db77b2c9a068da9a6931fefbfedf7d18ff49b056825ca4ca0 bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
verified arm-clang 4 161 {"compute":37,"discover":2,"remember":122} [null,null,2,null,null,null,null,null,null,null,2,null,null,null,null,null] bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
stats arm-clang ns 8949534548 6630230606 6263351953 5657133228 6832769146 ratios 1.3097961246413812 1.581991122942668
group short 29 1638142402 2323930300 2742382721 1639141614
group medium 10 547079589 355990735 379507803 631838008
group long 122 6457155114 3643241075 2834401812 3078989827
timing 307029915 1175635918 110337 127528 30307058 8612070047 38581 1732334917 4590827193 29702 2369963484 3586328852 23527 573833322 4776136127
```

### [v8-0-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267385)

```
draw 613b17146e797926 0 [2, 3, 16, 1, 10, 3, 47, 89, 2, 30, 10, 1, 72, 1, 1, 15] 303 2caec2a4624a2ac90a1e64876e5a529b60d084ec80c31a42a93236cb0fcf31d0 9b407148ee8b3202f1d5f4259acf83934f541bc2ec2e2bbe3c603f794be14350
Model name:                              AMD EPYC 7763 64-Core Processor
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
sealed x86-gcc 303 c78972e55cd8849c605277bfa347b22176252bffa404b87ad31c3df1f2631c13 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
verified x86-gcc 8 303 {"compute":78,"discover":8,"remember":217} [null,null,1,null,1,null,1,1,null,1,1,null,1,null,null,1] 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
stats x86-gcc ns 11514767194 6289203753 8149413183 8452631000 9704120213 ratios 1.186585382420798 1.36227018475076
group short 14 518147897 1019630812 1339934884 519736658
group medium 81 3118594306 1683285534 2257070975 3396680461
group long 208 7667605745 3375899319 4342020148 4325774557
timing 210340880 1251489213 57447 78366 43157331 11261190617 47208 1682167279 4396648386 46296 2197732344 5741293663 40997 2040405775 6201785901
```

### [v8-0-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267431)

```
draw 613b17146e797926 0 [2, 3, 16, 1, 10, 3, 47, 89, 2, 30, 10, 1, 72, 1, 1, 15] 303 2caec2a4624a2ac90a1e64876e5a529b60d084ec80c31a42a93236cb0fcf31d0 9b407148ee8b3202f1d5f4259acf83934f541bc2ec2e2bbe3c603f794be14350
Model name:                              Neoverse-N2
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
sealed arm-gcc 303 accf838b3967d2a42acffc4c059378957aefb3f52bdc0a1f2880df4a268c2d42 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
verified arm-gcc 8 303 {"compute":78,"discover":8,"remember":217} [null,null,1,null,1,null,1,1,null,2,1,null,1,null,null,1] 35edf33d858935b1e172dff6e0c42c617286a3e90a089b4d0fbe797f14504833
stats arm-gcc ns 18794512590 14083871502 14012863728 15527500516 16686999335 ratios 1.1262967183428607 1.2104016722223627
group short 14 853847940 1499374024 1677397867 854332982
group medium 81 5090359374 4098312852 4054170507 5451594873
group long 208 12609261546 8245206727 8040337511 8980528426
timing 240931003 1159498819 81672 112727 56791022 18496677838 46896 2496743775 11346149828 26840 2405682345 11366223540 31560 2236374839 13050081442
```

### [v8-1-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720/job/162418267500)

```
draw 613b17146e797926 1 [1, 3, 122, 4, 2, 2, 2, 2, 1, 3, 10, 3, 1, 1, 2, 2] 161 a44b929508d9cda42d2f220e57e1345e0886806693bf5b502fc7827bc5550eb6 40c572772aaca002b301e375612ca8caea2086ed723b17b0b99d8ab6b9df82d5
Model name:                              Neoverse-V3
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
sealed arm-gcc 161 927b220fcef16d325db49fd4c3ec3ff4b9ac968863391de11bb6233fde19e83c bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
verified arm-gcc 8 161 {"compute":45,"discover":2,"remember":114} [null,null,1,null,null,null,null,null,null,null,2,null,null,null,null,null] bb2513d3fd84b9682bda90532be7124995599d68dc45636494b799bbb307dd42
stats arm-gcc ns 7095638372 7183354435 6360892999 5512782045 6275683397 ratios 1.1306558860811824 1.2871247791186708
group short 29 1298779898 3219132613 2273229991 1301075081
group medium 10 437257253 526109285 477525933 633087298
group long 122 5087837614 3166399709 3338423830 3306868612
timing 271690268 762901352 41765 73339 16616806 6807257959 22560 3046327698 3865313909 22977 2033891767 4055287987 19021 550335582 4690695409
```
