# MathGraph Test Review

Find missing tests even when every result in the latest run passed. Compare two CTRF JSON reports locally in COSMOS. No account, network service or hardware required.

1. Install the gem in Admin → Plugins.
2. Open Telemetry Viewer → MATHGRAPH → TEST_REVIEW.
3. Try the example. Units failed and Timing disappeared.
4. Choose baseline and latest JSON files from the same suite (up to 5 MB each). Use COSMOS CLI script run with --format ctrf where available. Save only the JSON object.
5. Export review to keep the comparison.

Matches use exact suite and test names. Repeated names within a suite and inconsistent counts stop comparison. Check run scope and revisions separately. The example uses synthetic results. This release replaces the prerelease assurance screens.
