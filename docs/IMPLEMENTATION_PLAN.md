# Source expansion implementation plan

Plan created 2026-12-03. This is the execution order requested by the user. Commits
are intentionally small, with a coherent behavior/documentation change per commit.
The [research ledger](research/README.md) records actual public endpoint evidence.

## Completed prerequisites

1. Document every current project folder/file, then root navigation (13 Markdown-only
   commits including six current-design ADRs). Validate folder coverage and links.
2. Research official public interfaces and verify endpoint/date/location fields.
   Commit the dated study and 129 observed probes without raw job descriptions.
3. Establish binding [agent rules](../AGENTS.md) and [coding standards](CODING_STANDARDS.md).
4. Reinspect code and record [prioritized findings](CODE_REVIEW.md), preserving a
   passing 138-test baseline. This plan is committed before implementation.

## Implementation sequence and commit boundaries

1. Fix Remotive polling: one public catalogue GET per cycle; preserve normalized
   fields, fail clearly on malformed feed, add rate-budget/mapping tests and docs.
2. Tighten regional proof: remove GCC/timezone-only/distributed false positives;
   add versioned explicit country-list evaluation and focused regressions.
3. Extract shared XML entry/date/link parsing into a small source helper; preserve
   RSS behavior and add explicit region/location precedence tests.
4. Add 4dayweek v2: capped pagination over Egypt-remote and general-remote queries,
   full descriptions, original dates, job-country evidence, deduplication, attribution,
   toggle/workflow/docs and offline pagination/schema/failure/eligibility tests.
5. Add Working Nomads: one officially linked public-subset GET per run, unchanged
   provider URL/date/location, no premium access, toggle/workflow/docs and tests.
6. Add Teamtailor: typed public RSS board reader with published dates, namespaced
   locations, employer identity and onsite/hybrid/remote fidelity; config/tests/docs.
7. Add Pinpoint: join JSON job metadata and RSS dates by exact numeric `job.id`;
   full joined role sections, no deadline/creation-date substitution; config/tests/docs.
8. Add verified Egyptian employer boards in a separate data commit. Add the new
   Pinpoint/Teamtailor tenants only after their adapters pass tests. Retain historical
   targets, and distinguish verified endpoints from per-job Egypt eligibility.
9. Expand default feeds with verified Python.org and Real Work From Anywhere RSS;
   preserve summaries and uncertainty. Do not add comments feeds or dead guesses.
10. Add targeted architecture/configuration/documentation synchronization checks,
    update final inventories/counts and operational request-budget notes.
11. Run complete offline tests, Ruff lint/format, workflow lint, harmless CLI commands,
    folder/link checks and bounded source-parser smoke checks on saved public samples.
    Commit any actual fixes separately; update this plan with the outcome.
12. Push the feature branch, inspect actual remote checks and prepare a reviewable PR.
    Do not dispatch production discovery or merge this feature based on old PR approval.

## Acceptance criteria

Every project-owned folder has a guide and every new file has an inventory entry.
Every function remains at most 20 physical lines without compressed code. No runtime
new dependencies, credentials or CV/submission/browser/server functionality. New
sources use shared GET transport with bounded work. Explicit country exclusions win;
unknown remote eligibility remains review. Missing publication evidence stays missing.
Provider/board failures are isolated and visible. New settings reach scheduled runs.
All offline and remote required checks must pass on the published head.

## Source expansion outcome

Implementation and local verification complete on 2026-12-03. Scope delivered:

- 23 implemented connector types (10 ATS and 9 other public job APIs, plus Google
  Jobs, RSS, Hacker News and career pages). Activation still depends on settings.
- 109 board targets, including 12 newly verified Egyptian employer boards. Old rows
  are retained historical targets, not all revalidated live boards.
- Five default RSS feeds, including the two new verified feeds.
- Four new adapters, shared feed parsing, Remotive polling and Workable schema fixes,
  stricter geography, partial-page retention and configuration/documentation guards.
- Independent read-only code and documentation reviews completed. Their two code
  findings (country exclusion precedence and partial-page data loss) were fixed in
  separate commits with regressions.
- 230 offline tests passed locally on Python 3.15.2; Ruff lint/format, actionlint and
  harmless CLI help/source-list checks passed. Parser smoke checks against saved
  public responses normalized 309 jobs across the new providers/tenants without
  database writes, live searches or Telegram delivery.

Published as branch `discovery-source-expansion`, PR #3 against `main`. The reviewed
code/documentation head `d42ac5c47272b6c838cc50936f5858f2459158e9` passed all four
remote checks: Python 3.11, Python 3.12, Workflow lint and SonarCloud Code Analysis.
The final documentation-only commit records this result and replaces three stale
provider-help links, bringing the audit to 132 observations. GitHub checks on the PR
remain the authoritative status for the latest head. The source expansion stage used 31 small
commits, beginning with the documentation-only milestone. At that stage PR #3 was
open for review and production discovery had not been dispatched. Missing dates, uncertain candidate countries, at-least-once delivery
and historical registry limitations remain explicit in the relevant guides.


## CI and testing follow-up

The user subsequently authorized CI/test improvements, final PR review and merge.
This follow-up adds:

- HTTPX sync/async default-transport and DNS/TCP guards, with alternate-client and
  MockTransport regressions. Tests do not need socket permissions or live services.
- Local Markdown-link validation inside the regular offline suite.
- Strict pytest configuration/markers and strict unexpected xfail passes.
- Explicit collection of all `tests/`, a saved inventory, a single full-suite run per
  Python version, slow-test output and JUnit/inventory artifacts even after failure.
- Main-branch push plus PR/manual triggers to avoid duplicate feature-branch matrix
  runs, retaining Python 3.11, Python 3.12 and Workflow lint protected check names.
- Explicit Bash pipefail so `tee` cannot hide collection failures.

Local validation: 249 tests, Ruff lint/format and actionlint pass. The new source,
matching, configuration, registry, documentation and network-guard tests all appear
in the collection inventory. No new dependency or production workflow change is
needed. Final review and merge must use the exact published head after all required
remote checks pass; GitHub records the actual merge and main-branch CI outcome.
