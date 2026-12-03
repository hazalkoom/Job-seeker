# Architecture

The service has one flow:

```text
Public GET requests -> normalized Job -> canonical deduplication -> qualification
  -> SQLite discovery history -> Telegram card -> delivery receipt
```

`app/discovery.py` coordinates the flow. Source adapters return `Job` objects and do
not write to SQLite or Telegram. Each source runs independently in a bounded thread
pool; Himalayas additionally bounds its internal searches to three
workers. Remotive uses one catalogue request per cycle. A source error is reported by
connector and exception type, plus HTTP status when available, without printing
exception text, credentials or request URLs. Opt-in progress logs time source execution
inside each worker with a monotonic clock. CLI runs add a correlation ID and elapsed
duration to their JSON report; the same ID labels the CLI's log formatter.

The shared source transport only issues GET requests. It retries selected temporary
HTTP errors up to two times. Career crawling obeys robots.txt, visits only the
configured host, and bounds depth, pages, and request frequency. Its two-megabyte
parsing guard runs after receiving the response; it is not a streaming download cap.
JavaScript rendering, account login, and CAPTCHA handling are outside this service.

Matching lives in `app/matching/`: declarative preferences, date checks, experience
extraction, location evidence, scoring, and a small orchestration engine. Explicit
country restrictions take precedence over broad worldwide wording. Versioned explicit
country lists stay distinct from office locations; GCC/timezone overlap alone does
not establish permission to hire from Egypt. Himalayas country
and timezone lists are retained separately from workplace location. A range such as
1–3 required years is evaluated conservatively using its upper bound. Degree
requirements alone are not used to reject jobs.

`app/storage.py` preserves the existing jobs table and creates a separate receipt
table. Migrations add missing job columns without deleting rows or legacy tables.
Newly rejected listings are counted in reports without bloating the database; existing
records can still be reclassified. Read-only listing commands do not initialize missing databases. Database connections
are closed explicitly. Delivered aliases and expired/ineligible jobs are filtered before the pending-batch
limit is applied. Records awaiting delivery are requalified before being sent,
so an old pending listing is not blindly delivered later.

`app/telegram.py` is the only service module that issues POST requests. Cards contain
public listing facts, match/review labels, evidence, and a link for manual application.
Receipts are recorded after confirmed API acceptance. Ambiguous network/process
failures can produce duplicate alerts; delivery is not transactional across Telegram
and SQLite.

The CLI supports `run`, `sources`, `jobs` and `doctor`. A dry run executes GET-only source
searches and returns a preview without persistence or Telegram calls. Python imports
never start a run. No browser or candidate identity data is required.

`doctor` collects allow-listed configuration presence/budgets and installed package
versions. It shares source activation decisions with the runtime registry without
importing adapters. Storage owns its read-only SQLite quick/schema/count checks,
with a two-second SQL progress budget and one-second lock wait. Missing history is
reported without creating a database or directory; legacy history is identified
without migration. Counts contain no listing text, URLs or arbitrary status strings.

Every Python function, including test helpers, is at most 20 physical lines. Source implementations use
small parsers, page readers, and a shared registry instead of a large application
controller. See the development guide for the enforced checks.
