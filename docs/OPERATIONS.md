# Operations

## Local use

`python -m jobhunter run --dry-run` previews a real search without storing jobs or
sending messages. `python -m jobhunter run` sends new cards. `sources` lists enabled
connectors and `jobs --status match --limit 20` reads local history. Run `--help` at
either CLI level for arguments. The old `run --mode ...` commands are removed.

A normal run requires Telegram credentials before it begins searching. Exit code 0
means the search/delivery cycle completed, 1 means all sources failed or delivery
failed, and 2 means configuration or local I/O needs attention. Individual source
failures are included in the JSON report while other sources continue.

CLI run reports include `run_id` and `elapsed_seconds` (monotonic duration). The same
ID appears in stderr log lines. `source_errors` retains `source` and exception-class
`error`, with `http_status` for HTTP response failures, such as 403 or 429. Raw
exception messages and request URLs are deliberately omitted. Local command errors
name the error class and suggest configuration, filesystem or SQLite checks.

To investigate a real search, use `python -m jobhunter --verbose run --dry-run`.
This still contacts providers and can spend credits. Verbose application logs show
each source's worker execution time and result count, including timing on failures;
they do not enable HTTPX/httpcore request logging. Normal logs remain warning-level.
JSON stays on stdout and progress/errors go to stderr, so redirecting stdout keeps
a parseable report. Do not share local environment files or enable HTTP wire logging
to diagnose a credential-bearing integration.

## Offline local diagnostics

```bash
python -m jobhunter doctor
```

`doctor` makes no network requests, sends no messages and never initializes, migrates
or repairs history. It reports installed Python/runtime package versions, numeric
worker/page/timeout/alert budgets, and whether each Telegram setting is present.
Sources are `ready` (enabled with required local configuration), `disabled`, or
`unconfigured` (missing its named prerequisite). These states do not certify endpoint
availability, valid credentials or jobs eligible for Egypt. No tokens, chat IDs, API
keys, board values, request URLs, database path or listing content are returned.
Missing installed-distribution metadata is reported as an `unknown` version without
preventing the remaining local checks.

| Database state | Meaning |
|---|---|
| `ready` | Quick/schema checks passed; aggregate history and receipt counts are available. |
| `missing` | No history file; no file or parent directory was created. |
| `needs_migration` | Recognizable legacy jobs schema; normal additive migration has not been applied by this command. |
| `incompatible` | Missing/unrecognized jobs or receipt schema; do not reset the ledger to hide this. |
| `error` | Integrity, access, lock or SQL-budget check failed; only a safe error class/code is returned. |

`pending_rows` is the raw count of unnotified match/review rows, before eligibility,
receipt/alias deduplication and the alert limit. It is not the next delivery count.
Unrecognized historical statuses are grouped as `other` rather than printed.
Exit code 2 flags incompatible/error history; 0 means inspection completed, including
missing history or credentials. Back up existing history before a repair/migration.
SQLite work has a two-second progress budget plus a one-second lock wait per query;
an `OperationalError` can indicate a busy file or exhausted budget, not only corruption.

The command uses normal configuration loading. To isolate repository defaults from
local dotenv while debugging, use `JOBHUNTER_ENV_FILE=/dev/null`. Settings are still
parsed at import time, so invalid numeric environment values can prevent CLI startup;
inspect the named setting against [configuration](CONFIGURATION.md) in that case.

The database remains at the existing root path unless `DATABASE_PATH` is set. Keep
it between runs to preserve notification receipts. Back up the database before moving
it. Existing legacy tables stay intact but are not used by this service. There is no
need to delete or reset history when upgrading.

## GitHub Actions

The discovery workflow runs on `main` and can be dispatched manually. Its two daily
scheduled times are 06:00 and 18:00 Africa/Cairo. Set the repository variable
`JOBHUNTER_SCHEDULE_ENABLED=true` to enable scheduled runs.

Required repository secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
Optional secret: `SERPAPI_API_KEY`. Source registries are committed public data;
additional source variables and crawl/query budgets can be supplied through the
variables shown in the workflow. All current source toggles, board lists, matching
thresholds, search budgets, and alert limits can be set there.
`MAX_STRETCH_ALERTS_PER_RUN` defaults to five and accepts 0–5; it stays subordinate to
the overall alert limit and does not change the normal two-year experience ceiling.
The Actions summary contains fixed aggregate classifications, candidate/selected tiers,
deliveries and failures. Missing or malformed reports show as unavailable. The existing
`job-hunter-production` environment name is retained to reuse Telegram and source
secrets. Repository-level secrets also work. Any protection/approval rules
already configured on that environment still apply. Candidate files, browser
installation, and decryption keys are no longer used.

Each run restores the most recent available trusted `job-discovery-state` artifact and
uploads validated discovery history, including after a delivery failure. Integrity and
schema checks reject corrupt or unrelated databases without modifying them. Reruns
can restore their own previous snapshot. Artifacts
expire after 90 days. A new installation, expired/deleted history, or manual state
reset can cause repeat alerts. Version 4 submission-state artifacts are not imported
or deleted. The JSON search report is retained separately for 14 days.

Do not run overlapping local schedules against the same Telegram destination and
independent databases: separate histories cannot coordinate duplicate prevention.
This cleanup does not change OS timers or remote repository secrets/settings.

## Troubleshooting

- No messages: confirm credentials, check `classifications` and `source_errors`, and
  remember previously delivered jobs are intentionally suppressed.
- Only review results: inspect concerns on missing full descriptions, original dates,
  or Egypt eligibility. Expand company-board coverage rather than hiding the evidence.
- Delivery error: check the bot can post to the chat. Records are not marked delivered
  on a rejected API request and remain eligible for the next run.
  Temporary HTTP responses get at most three attempts, with delays capped at 60
  seconds. Missing/malformed/nonfinite retry metadata falls back to one then two
  seconds; it cannot crash the batch. Verbose retry logs contain status, attempt and
  delay only. After exhaustion, the run reports a delivery failure and leaves history
  pending without recording a receipt.
- Source error: check the named source configuration and public endpoint. Tests are
  offline; passing tests do not certify that third-party APIs are currently available.
- Too many results: lower `MAX_ALERTS_PER_RUN` or `MAX_STRETCH_ALERTS_PER_RUN`, raise
  score thresholds, disable review cards, or disable individual sources.
- Missing a site: add its public feed/ATS board/career URL. Login-only and JavaScript-only
  job pages are outside the current HTML crawler's capabilities.

## Source polling budgets

The normal schedule has two cycles/day. Extra manual/dry runs still contact sources
and consume their quotas. Disable a provider while repeatedly debugging other work;
`--dry-run` only disables persistence and delivery, not fetching.

| Source | Base GET budget per cycle, excluding temporary retries |
|---|---|
| Remotive | One catalogue request. Its guidance recommends at most four requests/day; manual reruns and retries can exceed this. |
| 4dayweek | Two queries, each capped by `SOURCE_MAX_PAGES` (default 3), 100 records/page. Repeated pages stop; later-page failures preserve earlier results with a warning. Published API limit is 60 requests/minute/IP. |
| Working Nomads | One request for the free public subset; no premium data or account access. |
| Teamtailor | One public RSS request per configured employer tenant. |
| Pinpoint | Two per tenant: metadata JSON and RSS dates. Unmatched job IDs receive no invented publication date. |
| Generic RSS | One request per configured feed; five defaults. |
| Workable | One widget request per board, plus details for relevant fresh listings missing descriptions. |

The new shipped tenants are seven Egyptian Workable employers, three Pinpoint tenants
and two Teamtailor tenants. Older registry rows remain targets rather than certified
live coverage. A healthy endpoint may contain only old, senior or ineligible jobs.
The dated [research ledger](research/README.md) records what was actually verified.
Never use a production delivery run as a source integration test. Offline fixtures and
saved public-response parser checks are sufficient for code review.
