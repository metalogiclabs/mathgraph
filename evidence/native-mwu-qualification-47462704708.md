# Native SciPy Mann–Whitney qualification — retained log excerpt

- Upstream revision: [6f9fede65849b39db0dc2526a640e44b2fa08e2c](https://github.com/scipy/scipy/commit/6f9fede65849b39db0dc2526a640e44b2fa08e2c)
- Research harness revision: [55f5b840507df9a91540c815266a74cafd506195](https://github.com/metalogiclabs/mathgraph/commit/55f5b840507df9a91540c815266a74cafd506195)
- Original change: [scipy/scipy#26237](https://github.com/scipy/scipy/pull/26237)
- Native execution: [run 47462704708, job 145491874341](https://github.com/metalogiclabs/mathgraph/actions/runs/47462704708/job/145491874341)
- Artifact: [15907778179](https://github.com/metalogiclabs/mathgraph/actions/runs/47462704708/artifacts/15907778179)
- [Replay harness](https://github.com/metalogiclabs/mathgraph/blob/55f5b840507df9a91540c815266a74cafd506195/native_replay.py) and [candidate repair](https://github.com/metalogiclabs/mathgraph/blob/55f5b840507df9a91540c815266a74cafd506195/apply_candidate.py).
- Environment: Ubuntu 24.04, Python 3.12.16, NumPy 2.5.5, SciPy 2.0.0.dev0+git20261204.6f9fede.

The lines below are selected verbatim from the completed native job logs, not a fresh run or a complete transcript. The original source was built into a wheel; the installed Python implementation was compared with the checkout before and after the candidate patch. The upstream negative control and candidate positive control used the same built environment.

```text
2026-12-05T01:46:46.7162557Z numpy==2.5.5
2026-12-05T01:46:47.6650035Z b656235877ef474a6368a40cf5f37977488d7ff98b97aca32fc6503b84813015  upstream/scipy/stats/_mannwhitneyu.py
2026-12-05T01:46:47.6650858Z b656235877ef474a6368a40cf5f37977488d7ff98b97aca32fc6503b84813015  /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/scipy/stats/_mannwhitneyu.py
2026-12-05T01:46:52.2664335Z scipy 2.0.0.dev0+git20261204.6f9fede /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/scipy/__init__.py numpy 2.5.5
2026-12-05T01:46:52.2667325Z FOCUSED 0 /12 passed; failures [(50000, 1, 'asymptotic', np.float32(0.0), 'MannwhitneyuResult(statistic=np.float32(32.0), pvalue=np.float32(0.041836172))'), (50000, 1, 'exact', np.float32(0.0), 'MannwhitneyuResult(statistic=np.float32(32.0), pvalue=np.float32(0.0006599868))'), (50000, 1, 'auto', np.float32(0.0), 'MannwhitneyuResult(statistic=np.float32(32.0), pvalue=np.float32(0.0006599868))'), (50000, 1, 'asymptotic', np.float32(0.0), 'MannwhitneyuResult(statistic=np.float32(-32.0), pvalue=np.float32(0.04144143))'), (50000, 1, 'exact', np.float32(0.0), "IndexError('index -32 is out of bounds for axis 0 with size 2')"), (50000, 1, 'auto', np.float32(0.0), "IndexError('index -32 is out of bounds for axis 0 with size 2')"), (50000, 1, 'asymptotic', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2528.0), pvalue=np.float32(0.05975423))'), (50000, 1, 'exact', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2528.0), pvalue=np.float32(0.05057899))'), (50000, 1, 'auto', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2528.0), pvalue=np.float32(0.05057899))'), (50000, 1, 'asymptotic', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2464.0), pvalue=np.float32(0.059229553))'), (50000, 1, 'exact', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2464.0), pvalue=np.float32(0.049299013))'), (50000, 1, 'auto', np.float32(2499.0), 'MannwhitneyuResult(statistic=np.float32(2464.0), pvalue=np.float32(0.049299013))')]
2026-12-05T01:46:52.2670050Z ORACLE 1386 / 1858
2026-12-05T01:46:52.2670185Z ORIGINAL PR REGRESSION True
2026-12-05T01:46:52.4155986Z 459572880aa34e9e9fedbd48b4f0633e2871c6b8aeb6b3667dcceff167e1e7c8  upstream/scipy/stats/_mannwhitneyu.py
2026-12-05T01:46:52.4156816Z 459572880aa34e9e9fedbd48b4f0633e2871c6b8aeb6b3667dcceff167e1e7c8  /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/scipy/stats/_mannwhitneyu.py
2026-12-05T01:46:57.0445070Z scipy 2.0.0.dev0+git20261204.6f9fede /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/scipy/__init__.py numpy 2.5.5
2026-12-05T01:46:57.0445469Z FOCUSED 12 /12 passed; failures []
2026-12-05T01:46:57.0445623Z ORACLE 1858 / 1858
2026-12-05T01:46:57.0445766Z ORIGINAL PR REGRESSION True
2026-12-05T01:46:58.8824613Z 76 passed, 169 deselected in 1.45s
2026-12-05T01:46:59.6938644Z SHA256 digest of uploaded artifact zip is 59a9b423f6e4b7597e2902d99f10135e3df75455ea030f59855341de88279ae1
```

## Scope

The oracle checks compare the returned statistic with the rounded exact integer pair-count reference; the 12 focused cases also check exact/auto p-values when applicable. For the one-observation second sample with no ties and U=2499, the exact one-sided lower-tail probability is 2500/50001. The unmodified native main revision exhibits order-dependent statistics and p-values; the repair corrects the tested cases. These results do not establish universal correctness, all Array API backends, behavior of all released versions, or a complete performance characterization. The existing-test run selected the MannWhitneyU tests from test_hypotests; 169 other tests were deselected. Candidate repair remains experimental. AI-assisted research and verification; not an independent human review or upstream submission.
