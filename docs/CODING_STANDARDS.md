# Coding and architecture standards

These rules apply to application code, CLI wrappers, tests, workflow helpers and
future integrations. Existing exceptions should be addressed through a small
behavior-tested change, not a mass reformat. Decisions are recorded in [ADRs](decisions/README.md).

## Readability and formatting

Use Python 3.11-compatible syntax, four spaces, Ruff format, and a 120-character
line target. Keep Ruff F/E9 checks clean. Each function, async function, property,
test and nested helper is at most 20 physical lines, including signature/docstring.
Do not pack statements, replace readable loops with side-effect comprehensions, or
make long expressions merely to pass the line limit. Each helper should name one
meaningful operation. Keep related helpers together in a module rather than adding
classes, registries, folders or forwarding layers without a concrete responsibility.

Use descriptive snake_case names, uppercase immutable configuration constants, and
public functions for cross-module reuse. New public interfaces should have useful
type hints; document evidence semantics and non-obvious decisions, not every trivial
statement. Provider field maps can be declarative at module level. Do not reformat
unrelated files or create an abstract framework for a single provider.

## Ownership and dependency direction

| Layer | Owns | Must not do |
|---|---|---|
| Sources | Provider GETs, paging, external-schema parsing, provenance and quality | Persist jobs, deliver Telegram, decide personal match status |
| Matching | Pure evidence qualification/scoring and reasons | Network, storage writes, provider fetches |
| Discovery | Bounded source concurrency, best-evidence deduplication, workflow | Reimplement provider schemas or transport |
| Storage | SQLite migrations, history, identity receipts and pending selection | Send network messages or drop legacy data |
| Telegram | Escaped cards, attribution, links, send/retry outcome | Change qualification or fetch jobs |
| Configuration / CLI | Bounded settings, explicit registry, commands and exit codes | Run jobs on import or proliferate overlapping scripts |

Prefer existing native structures and utilities. Share a helper only when multiple
real callers need identical semantics. Do not import another adapter's private
helpers; move genuinely shared feed parsing into a focused common module.

## Provider contract and evidence

`fetch_jobs() -> list[Job]` uses shared GET-only HTTP helpers and normalizes records
through `normalize_job`. A valid empty feed returns an empty list. An invalid response
shape or total provider outage raises a sanitized source failure; it must not silently
look like a successful empty search. Isolate malformed records and partial board
failures without swallowing systemic errors. Preserve original provider URLs and
required attribution; do not follow application forms or replace original dates with
crawl timestamps. Unknown/updated/posted date kinds must remain distinct.

Keep full, summary, metadata and unknown descriptions distinct. Required experience
uses conservative ranges. A candidate-country list excluding Egypt outranks worldwide
marketing text; absent country restrictions are unknown, not worldwide. Office/HQ
locations are not automatically applicant-country lists. GCC and timezone overlap do
not establish Egypt hiring permission. Honor explicit job restrictions before regional
heuristics. New structured eligibility formats need versioning and malformed-data tests.

All loops over pages are capped by validated settings and stop on provider completion.
Never follow arbitrary next URLs or make unbounded per-job requests. Use only documented
or officially linked public interfaces, verify real schemas, and record quotas/access
conditions. No secrets in URLs/logs/tests. New source toggles and board settings must
be wired to `.env.example`, configuration docs and the scheduled workflow.

## Verification and change discipline

Keep tests offline, disable dotenv leakage, use synthetic provider fixtures and temp
SQLite. Test mappings, original publication/updates/missing dates, country restrictions,
request budgets, empty/malformed feeds, duplicates and partial/total failures. Add
regressions for real defects; avoid implementation-mirroring tests without behavior.

Run focused tests and the 20-line guard with each code commit. Before publication run
all tests, Ruff lint/format, workflow lint, harmless CLI smoke commands, local Markdown
link/folder-inventory checks and inspect the diff for secrets/artifacts. Tests must not
search real sources or send Telegram. Live GET probes belong to research/review and
must be bounded, explicitly scoped and separate from the offline suite.

Keep dependency inputs and hashes synchronized; prefer zero new dependencies for
simple API/feed parsing. Preserve required CI check names `Python 3.11`, `Python 3.12`,
`Workflow lint`, and external SonarCloud. Do not change tracking/history or schedule
production runs to validate a source. Commit each coherent step with a purpose-based
message. Update folder guides and public-contract docs in the same step. No automatic
merge or release is implied by completing a feature branch.
