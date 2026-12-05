# SciPy MWU public-data qualification — retained native log summary

Upstream: [819afffd81d3c1a7355c3ddf043e1f53e597c88c](https://github.com/scipy/scipy/commit/819afffd81d3c1a7355c3ddf043e1f53e597c88c).
Experiment: [ea99f8de](https://github.com/metalogiclabs/mathgraph/commit/ea99f8debd2f5dcfdf151dbc38d6e5443406a0c8).
[Native job](https://github.com/metalogiclabs/mathgraph/actions/runs/47559739923/job/145798018566) and [artifact](https://github.com/metalogiclabs/mathgraph/actions/runs/47559739923/artifacts/15949913130). Artifact SHA256 d32b3a3eb64b9224fed6c203758d5cf831deb287f5575660727000e0a650dc18.
Ubuntu runner, SciPy 2.0.0.dev0+git20261205.819afff, NumPy 2.5.5. Original and patched checkout/install source SHA256 match independently: original b656235877ef474a6368a40cf5f37977488d7ff98b97aca32fc6503b84813015; fixed 459572880aa34e9e9fedbd48b4f0633e2871c6b8aeb6b3667dcceff167e1e7c8.

| Dataset | Group-feature pairs | Calls | Original mismatches vs rounded exact U | Fixed mismatches | Original order-dependent U | Fixed |
|---|---:|---:|---:|---:|---:|---:|
| RAND HIE | 24 | 72 | 6 | 0 | 5 | 0 |
| Diamonds | 413 | 1239 | 199 | 0 | 129 | 0 |
| NYC flights 2013 | 492 | 1476 | 300 | 0 | 164 | 0 |
| Total | 929 | 2787 | 505 | 0 | 298 | 0 |

Original 94 group-feature pairs had order-dependent p-values; fixed 0. No observed p=0.05 threshold flips on public datasets. No claim of independence of observations or validity of scientific inference; this is arithmetic on genuine public measurements cast to float32, not an audit of a published study.

Key native original flight witnesses:
- Carrier EV vs HA, air_time, n=51108,m=342, exact U=0: original/reversed/shuffled U=1,-1,0.
- Carrier EV vs F9, distance, n=54173,m=685, exact U=0: -2,0,0.
- Carrier EV vs HA, distance, n=54173,m=342, exact U=0: -2,0,0.
- Carrier EV vs VX, distance, n=54173,m=5162, exact U=0: -2,0,0.
All repaired calls match rounded exact U, including these negative witnesses. p-values underflow to zero for these examples; no decision flip demonstrated.

Range-counter caveat: 7 original and 3 repaired flags include three calls with exact U=n*m=63363550, which rounds to float32 63363552. Those three are ordinary output representation, not a failure of exact accumulation. Four original negative values and zero repaired negative values remain. The raw range flag must not be described as seven actual arithmetic defects.

Public input:
- [Flights CSV](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/1dcc2bf5f955cc1224a3e1307256e1fe86b68dae/csv/nycflights13/flights.csv), SHA256 b791a2590c9167aa0bd3cb45af3f64101180878cf088c183eae4011e3a654f42.
- Diamonds SHA256 9574730b03aba241d899c4a97511c5061b19358fab89510774fb6c24168345c4.
- RAND HIE SHA256 9f6c87d05aef087a82cc4465310c8cd3f38327be6eafa43bd81fb98c4f3d088c.
All pinned URLs and comparison rules in experiment commit.

WARRANTED_BOUNDED: public-data negative U and order-dependent U, corrected in tested NumPy grid without float64 promotion in the candidate helper. UNKNOWN: real-world significance changes, universal correctness, performance, all backends, independent human review, upstream acceptance. AI-assisted investigation. No new upstream comment or PR submitted by this experiment.
