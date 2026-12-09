# Local qualification — 9 December 2026

Bounded execution only: six local test methods passed in normal and optimized Python, including all 27 claim-state combinations, 15 malformed-record controls, four bad pin controls, five synthetic lifecycle stages and loopback HTTP GET/401/no-redirect checks. Actual MathGraph service test skipped (checkout unavailable); real COSMOS runtime not run (Docker unavailable). Ruby gem built and unpacked; 7/7 source members byte equal. No real mission, native Nyx execution or customer validation.

Gem SHA-256: `ae1b1eb321b58585b875c337112d4b95a6af0bd1001fca4297e2e1df8b8896cc`

Local source SHA-256:

- `README.md`: `b10759bc90716b50ea644d745146b353826e2f081a1b3ff0098e2be990445bab`
- `openc3-cosmos-mathgraph.gemspec`: `bac8fed8d1818e9f6b2e99f9c19a81b59fd9a7d1bf9f79ea575202e67abfda81`
- `plugin.txt`: `8c468fc1528cadb3253b8c806b353c493561245c6e260b21608d3ca380e11546`
- `targets/MATHGRAPH/cmd_tlm/assurance.txt`: `dfd69f54e81639d60c6d759e2897737d858daf6c20576e31ca52eced25c92cba`
- `targets/MATHGRAPH/lib/bridge.py`: `532a386478c73cd0a7df53e63c8defd0bdb1df2747110b8c6b71176a34cdf2c6`
- `targets/MATHGRAPH/procedures/demo_assurance.py`: `d307f5baf3e660bec851aede55246c76345374719489e2bd2604924d2d684699`
- `targets/MATHGRAPH/procedures/poll_assurance.py`: `72fe1e105413fd4e92a71f47c83d498ad6d2dccf8d183c1f080d8f2449b0f4f2`
- `targets/MATHGRAPH/target.txt`: `3b64255fd4b23044a2b4e363d8bc358168cc39fdba1b7ad36bbf619137fdc060`
- `tests/test_bridge.py`: `1e8c03be670c5f81b4f492ea23c8ab218b905e4dff68562a4b5f315234206102`
- `tests/test_real_service.py`: `54995c1fe118828492fe462a2130a2e5632e692eede0b1442e2af3ad2a0f969b`

The GitHub workflow is an independent candidate gate, not evidence of its success.
