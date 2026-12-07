# MathGraph assurance version service

Run the existing adopted-witness engine with a persistent shared history and a browser review page. Each project has named assurance branches. An event records the Git revision, bounded observations, adopted requirement version, purpose, conditions, unresolved questions and the previous event. A changed requirement needs an explicit reviewed adoption; a changed implementation needs fresh observations.

This release consolidates the witness-result corrections from #303, selected-module/deferred checking from #301 and caller discovery from #304. It uses the existing native witness, casebook, dependency resolver and receipt-history code. The older formal/native Boundary Warrant research in #261/#262 remains a separate qualification; this service does not promote its reports into kernel-accepted mathematical proofs.

## Start a persistent service

Use Python 3.10+ on Linux or macOS and a dedicated environment. Install a reviewed MathGraph source revision with `python -m pip install /path/to/mathgraph`. The base package has no runtime dependencies. Keep the database and witness state outside the checkout.

```sh
export MATHGRAPH_ASSURANCE_ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
mathgraph-assure serve --database /srv/mathgraph/assurance.sqlite
```

The browser page is at `http://127.0.0.1:8766`. The process must remain running. The database survives process restarts; it needs a persistent volume on a hosting platform. Back up the database before moving or replacing it.

For a container, build `docker build -f deploy/assurance/Dockerfile -t mathgraph-assurance .`, then:

```sh
docker run -d --name mathgraph-assurance \
  -p 127.0.0.1:8766:8766 \
  --env MATHGRAPH_ASSURANCE_ADMIN_TOKEN \
  --volume mathgraph-assurance-data:/data \
  mathgraph-assurance
```

For remote use, place it behind an HTTPS reverse proxy with network access controls and request limits. The CLI refuses to send credentials to a remote plain-HTTP endpoint. Provision hosting and backups separately; no cloud resource or recurring charge is created by installing the package.

## Create a project

```sh
mathgraph-assure project --service http://127.0.0.1:8766 \
  --id flight-library --title "Flight library" \
  --repository metalogiclabs/example-consumer
```

This administrative command prints project read and write credentials **once**. Put them in the team's secret manager. Give the read credential to reviewers and the write credential only to trusted evidence producers. The admin credential cannot be used to read a project through project endpoints; project credentials are scoped to their project. This version uses shared project credentials, not individual user accounts, SSO or a complete approval workflow. A writer's `--reviewed` assertion records that writer's adoption decision; it is not evidence of independent human ratification.

Use `mathgraph-assure rotate-project --service SERVICE --project PROJECT` with the admin credential to replace both project credentials. Old credentials stop working and history remains. This command prints the replacement credentials once.

The repository field is a project label. The service does not fetch that repository or independently authenticate a claimed Git commit. Trusted collectors measure and report the source identity.

## Adopt and publish a requirement

Use the [existing adoption workflow](codex-edit-assurance.md) to supply `.mathgraph/claim-dependencies.json`, an executable trusted witness and optional independently reviewed casebook. Source inputs and relevant runtime configuration must be declared. Adoption runs the witness and requires its baseline to pass.

```sh
mathgraph-assure adopt --root /work/consumer --state /work/assurance-state \
  --checker /trusted/check-consumer --casebook .mathgraph/cases.json
export MATHGRAPH_ASSURANCE_TOKEN='PROJECT_WRITE_CREDENTIAL'
mathgraph-assure publish --service https://assurance.example.org \
  --project flight-library --state /work/assurance-state \
  --purpose "Preserve the selected export's reference frame" \
  --condition "The declared runtime and fixtures are used" \
  --reviewed --reason "Maintainer adopts the reviewed export behavior"
```

Publication performs a **fresh full replay through the existing local adapter** and records all adopted claims. It strips local checkout paths and opted-in source excerpts from the shared contract. Witness observations and casebook values can still contain sensitive data; review them before publishing. The local observation chain and matching archived adoption are checked before upload. Git commit/dirty identities are measured before and after collection. An unobserved intermediate edit or undeclared dependency remains outside that check.

Unsettled purpose is retained as an unresolved question if no purpose is supplied. `--unresolved "Which time budget does the consumer require?"` can record a specific open judgment. A finite PASS does not close that question. The dashboard shows both.

Subsequent `publish` calls keep the purpose, conditions and unresolved questions unless explicitly replaced. Re-running adoption with a new measurement identity alone does not change the requirement version. Changing its statement, expected examples, witness identity, purpose or recorded conditions requires `--reviewed` and a reason. A failed or indeterminate observation is retained; it does not become a new passing baseline automatically.

Use `--clear-unresolved --reviewed --reason "..."` to record an explicit judgment resolving the previously open questions. A passing witness alone never clears them. The service reports the broader outcome as unresolved or not independently assessed, separately from finite observation status.

## Review changes, branches and withdrawals

Open the browser page and enter the project, assurance branch and read credential. The credential stays in memory for the page session. The page shows current recorded claims, counterexamples, purpose, unresolved questions, timeline, comparison and history export.

```sh
mathgraph-assure service-status --service https://assurance.example.org \
  --project flight-library --revision FULL_GIT_COMMIT
mathgraph-assure history --service https://assurance.example.org \
  --project flight-library --out /work/history.json
mathgraph-assure diff --service https://assurance.example.org \
  --project flight-library --before EVENT_SHA256 --after EVENT_SHA256
```

Without `--revision`, status means **last recorded observation**, not the state of a live remote checkout. With an unmeasured revision, or when the observation describes a dirty worktree rather than that clean revision, the assessment is UNKNOWN. The original observation remains visible for audit.

Use `publish --branch candidate --from-event EVENT_SHA256 ...` to fork assurance history from an existing event. Updates use an expected parent. Concurrent writers receive a conflict instead of overwriting newer history. Branch names are short labels; slashes are not supported. The history preserves fork ancestry. To assess a Git merge, run the existing merge-revision gate or publish a fresh replay of the merged checkout. The service does not union passing branch guarantees and infer a passing merge.

```sh
mathgraph-assure withdraw --service https://assurance.example.org \
  --project flight-library --path src/export.py \
  --reason "The supporting source evidence needs review"
```

Withdrawal uses the existing declared-route resolver. Claims losing their last support route become UNKNOWN; independent routes and unrelated claims survive. A subsequent fresh full observation replaces the withdrawn observation. The withdrawal and reason remain in history. This is scoped support maintenance, not a finding that the mathematical proposition is false.

## Audit, export and backup

Each event is content-addressed, links its parent and is written in one SQLite transaction with its branch-head update. Reads verify the complete parent chain. A partial write rolls back. No HTTP operation deletes history or executes a submitted witness.

```sh
mathgraph-assure verify-history --file /work/history.json --head RETAINED_HEAD_SHA256
mathgraph-assure backup --database /srv/mathgraph/assurance.sqlite \
  --out /backups/assurance-20261207.sqlite
```

Retain the head digest through an independent trusted channel. A hash chain detects corruption relative to that retained head. An administrator controlling the complete database and all retained heads could replace the history; this version is not an independently anchored transparency service. Backups contain evidence and hashed credentials and need the same access controls as the live database. Backup refuses to overwrite an existing destination.

## HTTP interface

All data endpoints require `Authorization: Bearer ...`. Bodies use strict finite UTF-8 JSON with unique object keys and a 2 MB maximum. No CORS access or cookie authentication is enabled.

| Method | Path under `/api/v1/projects` | Role / operation |
|---|---|---|
| POST | `/` | Admin: create project and issue credentials |
| GET | `/` | Admin: list project labels |
| POST | `/{project}/credentials` | Admin: rotate project credentials |
| GET | `/{project}/refs` | Reader: assurance branch heads |
| GET | `/{project}/branches/{branch}` | Reader: last recorded assessment; optional `?revision=...` |
| GET | `/{project}/branches/{branch}/history` | Reader: complete hash-linked ancestry |
| POST | `/{project}/branches/{branch}/events` | Writer: append observation or evidence withdrawal using expected parent |
| GET | `/{project}/events/{sha256}` | Reader: exact event |
| GET | `/{project}/compare?before=...&after=...` | Reader: requirements and observed-status comparison |

`GET /health` is an unauthenticated readiness response. `GET /` is the static review shell. An authenticated producer can submit a report directly; authentication establishes project-writer authority, not the report's truth. The service validates structure, coverage, pinned expectations and internal verdict consistency. It does not independently repeat remote execution, validate an undeclared assumption or decide what a person should want.

## Qualification

Run `python -m pytest -q tests/test_assurance_service.py` and the existing hook/casebook/impact/resolver suites. The service workflow also builds the installed wheel, runs native client/merge qualification through the existing workflow, and smoke-tests the container.

```sh
python examples/assurance_service_demo.py --directory /tmp/mathgraph-assurance-trial
```

The trial creates an illustrative Git consumer, starts the installed HTTP service, adopts three claims, observes a regression, selectively withdraws evidence, repairs the code, rejects an unreviewed requirement change, records its reviewed adoption, exports/verifies history and checks a database backup. It stops the service when done. It does not represent independent customer adoption or demonstrated commercial benefit.

Remaining operational scope: individual identities and approval roles, independently anchored receipts, large-history pagination, notifications, managed hosting and an independent-team adoption trial. These remain explicit release limits, rather than being inferred from successful fixture runs.
## Browse the candidate catalogue

Use `mathgraph-assure catalogue --prompt 101 --format markdown` to navigate from
a candidate gap to existing checks, Actions, pinned examples and limitations.
See [the catalogue index and inventory](assurance-catalogue.md). This read-only
command does not alter project contracts or turn references into verified claims.
