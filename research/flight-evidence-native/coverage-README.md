# Public-log claim coverage demonstration

SkyRelay's public MCP documentation says a get-flight response can contain up to 100 position-track points. This is **not** a test of SkyRelay or its actual sampler. A deliberately generic, frozen evenly-ranked 100-point reduction is applied to two real archived logs; no live traffic or control occurs.

The query family is: no eligible recorded horizontal speed estimate in a declared interval exceeded a chosen non-negative threshold. Speed is computed from estimator north/east velocity; this is not an independent physical speed measurement or a flight safety threshold. Ten equal-duration log windows (not flight segments) are formed. An incomplete track cannot establish absence of unobserved estimates. Exact source-scoped window maxima are the sufficient statistic for all upper-bound queries in this family. A global maximum and its timestamp do not locate all window maxima. The formal Nat model in Coverage.lean proves the distinction/evidence-only ambiguity, not vehicle physics, parser correctness, or the continuous measurement model.

The direct decoder receipt was computed after freezing the policy, before the new native-library check. The native qualification compares against that receipt. The threshold grid is derived deterministically from each window's recorded values and their adjacent midpoints; the counts are threshold-query cases, not independent flights or actual operational violations.

Open coverage-demo.html locally. See coverage-receipt.json for the frozen rule and data. To replay install pymavlink==2.4.50, pyulog==1.4.0, playwright==1.66.1 and run coverage-qualify.py, then coverage-browser.py. Raw source files are fetched, hash checked, and not committed.

Documentation: https://www.skyrelay.us/docs/mcp/overview/ · https://www.skyrelay.us/docs/link/flight-recordings/ · https://supported.ardupilot.org/dev/docs/extended-kalman-filter.html · https://docs.px4.io/v1.16/en/msg_docs/VehicleLocalPosition
