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

The database remains at the existing root path unless `DATABASE_PATH` is set. Keep
it between runs to preserve notification receipts. Back up the database before moving
it. Existing legacy tables stay intact but are not used by this service. There is no
need to delete or reset history when upgrading.

## GitHub Actions

The discovery workflow runs on `main` and can be dispatched manually. Its four daily
scheduled times are 03:17, 09:17, 15:17, and 21:17 Africa/Cairo. Set the repository
variable `JOBHUNTER_SCHEDULE_ENABLED=true` to enable the schedule.

Required repository secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
Optional secret: `SERPAPI_API_KEY`. Source registries are committed public data;
additional source variables and crawl/query budgets can be supplied through the
variables shown in the workflow. All current source toggles, board lists, matching
thresholds, and search budgets can be set there. The existing `job-hunter-production` environment name is retained to reuse Telegram
and source secrets. Repository-level secrets also work. Any protection/approval rules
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
- Source error: check the named source configuration and public endpoint. Tests are
  offline; passing tests do not certify that third-party APIs are currently available.
- Too many results: lower `MAX_ALERTS_PER_RUN`, raise score thresholds, disable review
  cards, or disable individual sources.
- Missing a site: add its public feed/ATS board/career URL. Login-only and JavaScript-only
  job pages are outside the current HTML crawler's capabilities.
