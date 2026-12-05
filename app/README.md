# Application package

The application discovers public job listings, classifies them, remembers delivered
jobs, and sends links for manual application. Importing the package does not start
a discovery cycle. Configuration loading performs limited read-only dotenv/CSV reads.

| File or folder | Responsibility |
|---|---|
| `__init__.py` | Package identity; no run loop or framework initialization. |
| `cli.py` | Builds `run`, `sources`, `jobs` and `doctor`; dispatches commands, correlates run reports/logs, sanitizes command errors and exposes exit codes. `--verbose` enables application progress. A normal run requires Telegram configuration; `--dry-run` does not. |
| `config.py` | Frozen `Settings`, environment parsing and bounds, dotenv selection, board registry loading, and defaults. Process environment wins over dotenv. |
| `discovery.py` | Coordinates concurrent sources, safe per-source status/timing diagnostics, canonical/ATS deduplication, classification, persistence, shared priority ranking, and bounded delivery. Stale/ineligible/duplicate rows are removed before filling the pending batch. |
| `diagnostics.py` | Allow-listed local interpreter/dependency versions, source activation, credential presence, numeric budgets and read-only history health. Never fetches or delivers. |
| `models.py` | Shared `Job` dataclass: provider identity, public listing text, date semantics, workplace, eligibility, and description quality. Its `text` property combines searchable job text. |
| `storage.py` | SQLite connections, additive legacy migrations, job upserts, canonical delivery receipts, read-only listings/health counts, and pending-row selection. Health queries have progress/lock budgets and never migrate. It keeps existing legacy tables intact. |
| `telegram.py` | Escaped match/review cards, a manual-application button, bounded Telegram retries with malformed/nonfinite delay fallback, safe retry progress and API acceptance checks. This is the only production module issuing POST requests. |
| `text.py` | Shared Beautiful Soup HTML-to-text handling. Removes script/style contents and avoids custom HTML-stripping regexes; supports paragraph-preserving extraction. |
| `urls.py` | Removes tracking/fragment differences without discarding identifying query values; recognizes known ATS posting/application URL aliases. |
| [`matching/`](matching/README.md) | Evidence-based eligibility, experience, freshness, quality, and scoring. |
| [`sources/`](sources/README.md) | Provider-specific GET discovery and public-page/feed parsing. |
| `README.md` | This application boundary and file inventory. |

## Runtime boundaries

Sources return `Job` values; matching returns explanations; discovery coordinates;
storage owns persistence; Telegram owns delivery. A dry run fetches and classifies
but does not write history or send messages. A normal run stores surviving candidates
and updates existing classifications, then selects a fresh priority-ranked pending
batch within the overall and stretch alert caps. Preview uses the same ranking without
writing history.

SQLite delivery receipts are recorded only after Telegram accepts a message.
Network/process failures around that boundary can still cause a duplicate; there is
no distributed exactly-once transaction. Source failures are isolated and reported
by source and exception type rather than dumping credential-bearing request URLs.

Start with [the root guide](../README.md), [architecture](../docs/ARCHITECTURE.md),
or [configuration](../docs/CONFIGURATION.md). Operational tools belong in the CLI,
not in overlapping one-off application scripts.
