# MathGraph Assurance for COSMOS — release admission (candidate)

## Qualified predecessor

Exact source 3d2d6255e152a2aa519be09b8d8b4c3f5e8e4f8b; [run 48180331233](https://github.com/metalogiclabs/mathgraph/actions/runs/48180331233), both jobs success; native COSMOS 7.4.1 installed. 11/11 normal and 11/11 optimized tests, 9/9 gem member byte comparison; 5/5 synthetic readbacks, 2/2 native synthetic freshness and 4/4 installed recorded lifecycle (EMPTY, PASS, STALE, RESTORED). See [installed job log](https://github.com/metalogiclabs/mathgraph/actions/runs/48180331233/job/147881260473). No live spacecraft claim.

Independent archive download, ZIP integrity and SHA-256 check on 2026-12-09 NZ:

- [Gem ZIP 16224973928](https://github.com/metalogiclabs/mathgraph/actions/runs/48180331233/artifacts/16224973928): bd4e0dca502e0b152d524f096efe646ea526678015eb980b79c5489770ba99fe; inner gem c72de55c1bfa3ed1109319e1ff69b09777175157861ae40db661cb389d819245; nine data members.
- [Synthetic installed log ZIP 16226736464](https://github.com/metalogiclabs/mathgraph/actions/runs/48180331233/artifacts/16226736464): 6be700171740120c106537a22e12e1d245e9ccfc4323a91f2ff3af832b7966a8. The ZIP contains the synthetic log, not the complete recorded lifecycle; the latter is in the hosted job log. This candidate adds a separate retained recorded receipt.

## Qualified file-credential predecessor

Exact source b4d77f000852b0b1bc8a5bd1b3b53cf2a39373b2, [run 48185739126](https://github.com/metalogiclabs/mathgraph/actions/runs/48185739126): 2/2 jobs SUCCESS, 12/12 normal and optimized tests, 9/9 gem members, 5/5 synthetic, 4/4 recorded and 2/2 credential removal/recovery. [Gem ZIP](https://github.com/metalogiclabs/mathgraph/actions/runs/48185739126/artifacts/16229216939) SHA-256 570c460f1ab0b42569182df819986a121b5950c3c3085b4334e7ffa0c76dfdaf; inner gem 267ca6febedd44d134db1ea44534f47b5a9011f8dd0b3c54bb60a9105452b2bd. [Receipt ZIP](https://github.com/metalogiclabs/mathgraph/actions/runs/48185739126/artifacts/16228903536) SHA-256 3d111e855836e6cad23da4cbcae94ba1c2c086c7813a68c5d06f48d1b68321f0. Independent hashes recorded in PR #331; transient prior-state observations before detection retained. Production secret-manager delivery remains open.

## New candidate: native console pre.2

New atomic synthetic and recorded display packets, native Telemetry Viewer widget and screen buttons, browser-local expiry and polling watchdog. Demo requires no credentials; recorded mode remains separate and relies on the configured independent monitor. Proposed acceptance: first meaningful displayed PASS within 120 seconds and full guided lifecycle comprehension within 300 seconds, measured on already-installed COSMOS; the CI browser replay measures scripted interaction only, not human comprehension. Require actual installed screenshots and results, including browser polling interruption, synthetic/recorded mode separation, expiry and selective withdrawal. The recorded monitor and its browser display need installed end-to-end credential loss/recovery and monitor-stop tests before promotion. No claim of instantaneous withdrawal during browser suspension. Preserve prior receipts; do not release on pure policy tests alone.

Source-backed packaging repair: OpenC3 7.4.1 WidgetModel.deploy reads both the UMD file and companion .map during actual deployment (not validation-only). Include an identity source map and disable ERB for the hand-authored widget. Extend installed qualification to one continuous recorded browser session: initial UNKNOWN, recorded PASS, credential withdrawal/recovery, monitor stop/restart with publisher still active, publisher stop/restart, and explicit identity checks. Replay CLI uninstall, exact predecessor install, version upgrade, fresh browser and final uninstall. Do not claim these newly added gates pass until fresh run evidence is inspected.

## Store submission draft (not submitted)

Product: MathGraph Assurance for COSMOS. Publisher: Metalogic Labs. Category: software assurance / telemetry integration (select actual Store category when available). Summary: Know when your evidence no longer supports your confidence. Continuous, evidence-backed assurance inside COSMOS, with independent expiry monitoring. Description: expose existing MathGraph claim states in COSMOS, demonstrate synthetic PASS/FAIL/UNKNOWN and independently withdraw a recorded verdict when publisher observations expire. Requires an existing MathGraph service and adopted three-claim contract for recorded mode. No flight-safety, live evidence freshness, spacecraft command or autonomous remediation claim. Evaluation runtime: COSMOS 7.4.1; broader compatibility unverified. Support: repository issues, subject to maintainer approval. See https://openc3.com/news/cosmos-app-store-opening and https://docs.openc3.com/docs/getting-started/generators.

## Admission gates

- [x] Qualified predecessor and downloaded hashes.
- [x] File-credential predecessor hosted tests and archive integrity.
- [ ] Native console candidate package, installed browser journey and screenshot receipts.
- [ ] Installed recorded console credential loss/recovery, monitor expiry and publisher expiry.
- [ ] Clean upgrade/uninstall replay, keyboard and accessibility review, independent timed operator evaluation.
- [ ] Operator secret-manager mount and file permissions independently accepted.
- [ ] Owner approves plugin-specific distribution license (no LICENSE or LICENSE.md at predecessor root, no license field in gemspec or pyproject; do not infer permission from public source). Official generator guidance lists OpenC3, MIT or Apache; owner must decide scope; do not license the rest of MathGraph implicitly.
- [ ] Obtain actual authenticated Store submission guidelines, exact gemspec fields and cover constraints, add cover and approved license to package; do not invent requirements or version 0.1.0 final.
- [ ] Independent clean operator acceptance with attributable environment/version, observed sequence, and redacted logs.
- [ ] Freeze final version, rebuild and qualify exact gem, verify digest, owner sign-off and Store submission.
- [ ] Store reviewer approval and actual listing link before claiming publication.

Keep commercial service terms separate from free Core plugin distribution. No licensing commitment, external submission, operational deployment or acceptance is represented by this document.
