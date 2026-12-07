# Owned demo result withdrawal

Run 47780571734 failed before job startup. The observed GitHub annotation says
public repositories restrict `pull_request_target` unless an Actions policy
allows it. This repair preserves that policy and removes the target trigger.

The withdrawal job handles only `pull_request` synchronize events with head and
base in `metalogiclabs/mathgraph`. It checks out immutable controller
`589591f9b487e7c618fb7a3da1591bb08948c12e`, descended from the previous trusted
controller `64cba8b569dede1fba266e0ec066e524a00c139c`, and runs all 100 mention
tests before credentialed withdrawal. Event validation also runs inside the
controller before credential use. The job never checks out or executes PR code
and has no model key. It changes only stale bot-authored demo observations.

The exact owner-authored issue-comment Check/Fix route stays pinned to its
previous controller and keeps its existing model-budget and command guards.
Neither repository policy nor token permissions is expanded. Fork events do
not use the owned withdrawal route; this is the deliberately bounded demo.

Local qualification: `node --test
integrations/mathgraph-check-github/mention-*.test.mjs` passed 100 tests. This
establishes controller behavior, not actual Actions startup or publication;
those require the workflow's recorded synchronize run.
