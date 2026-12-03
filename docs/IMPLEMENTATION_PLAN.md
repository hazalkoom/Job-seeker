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

## Outcome

Implementation pending at plan creation. Update this section after verification with
actual source/board counts, tests, commit range, known limits and remote CI outcome.
