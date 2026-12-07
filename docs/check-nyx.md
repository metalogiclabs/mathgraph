# Nyx in MathGraph Check

The existing Check CLI now supports `mathgraph-assure check-nyx --root DISPOSABLE_NYX --revision FULL_SHA --out NEW_DIRECTORY`. It runs the existing 19 finite frame, configuration and precision probes with frozen expected behavior. It uses the existing fixed-inventory profile to show five explicitly unassessed obligations beside their results. All 24 proposed obligations remain visible. Owner-confirmed N stays zero until independent review is supplied; these placeholders are not a complete mission inventory.

Use a clean disposable public `metalogiclabs/nyx` checkout. The capability supports the pinned fork and exporter-only changes, plus README/docs changes. Other dependency changes return UNKNOWN; their old evidence is not transferred. Preparation reuses the existing nonpremium shim and records an instrumented consumer commit, probe digests, native dependency lock and toolchain. The original subject is not patched in its upstream repository. The current probe inventory is author-proposed, not owner ratified.

The command returns 1 for observed failing finite obligations, 2 for indeterminate/unassessed evidence and 0 only if everything in the inventory passes. The qualification workflow can succeed while the Check report says FAIL: that green workflow establishes complete reproduction, not passing Nyx behavior. Report artifacts retain raw output, per-claim status and an HTML/Markdown review page. The App publisher independently recomputes the projection from raw named-test output before publication. Trust in the execution collector remains necessary.

## Existing App path

`check-pr-selfserve-v2.yml` retains its historical L4YAML repository-dispatch path and adds a Nyx workflow-dispatch entry with exact `nyx_pr` and `nyx_head`. It calls `check-nyx.yml`: a native job executes without App/model credentials; a separate default-branch publisher uses the existing MathGraph Check App identity and transport to publish `MathGraph Check / Nyx export` on the same-repository open fork PR. It validates the current PR head before publication. Failed obligations produce a failure check; unassessed obligations prevent a success check.

The App must have a Nyx installation with checks-write, contents-read and pull-requests-read permissions, and the existing private key secret must be provisioned. Missing permission/installation is a transport limitation, never a native PASS. This change does not redeploy the historical Worker or claim that `@MathGraph -check` webhook commands now route Nyx automatically. The explicit workflow entry is the supported route until that separately deployed boundary is qualified. PR qualification never receives App secrets or publishes on an aerospace PR.

## Source integration

This change integrates qualified sources from #313/#314/#315, preserving main's catalogue. Native probe asset copies in the installed wheel are tested byte-for-byte against their qualified source files; source changes must update both deliberately. Shared Nyx preparation is extracted from the original demo so the installed capability and previous lifecycle replay use the same code.
