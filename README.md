# Job Hunter — Search and Telegram Alerts

A personal job-discovery service for an early-career developer in Egypt.
It searches public job APIs, company boards, RSS feeds, hiring threads, Google Jobs
(optional), and configured career websites. It sends relevant job links to Telegram.
**You review each job and apply yourself.**

## Start

Python 3.11 or newer is required; CI checks Python 3.11 and 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --require-hashes --only-binary :all: -r requirements/runtime.lock
cp .env.example .env
# Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env.
python -m jobhunter run --dry-run
python -m jobhunter run
```

`--dry-run` searches real public sources and may use SerpAPI credits if configured.
It writes no database records and sends no Telegram messages. `run` saves discovery
history and sends new job cards. Failed deliveries stay pending for another run.

## Search coverage

Twenty-three connector types cover ten ATS platforms, nine remote/international job
APIs, Google Jobs, RSS/Atom, Hacker News, and public career pages. The shipped registry
currently contains 109 company-board entries; entries are search targets, not a claim
that every endpoint is live. No API key is required for the public sources.

Add company boards in `data/ats_companies.csv`, feeds with `RSS_FEEDS`, and websites
with `CAREER_PAGES=Company|https://example.com/careers`. Career crawling follows
same-host job links with depth/page limits and respects robots.txt. Source failures
are isolated and reported. Coverage depends on the configured sites and their public
interfaces; this is a bounded search system, not an index of the entire internet.

## Commands

```bash
python -m jobhunter sources
python -m jobhunter doctor
python -m jobhunter run --dry-run
python -m jobhunter run
python -m jobhunter jobs --status match --limit 20
```

`python run_once.py` remains a small compatibility entry point for existing local
search schedules. All other operations use the CLI above.
`doctor` checks local configuration presence and history read-only, without contacting
sources or Telegram. See [operations](docs/OPERATIONS.md) for its states and exit codes.

## How results work

The matcher checks target roles and technologies, seniority, mandatory experience,
posting freshness, language requirements, and eligibility from Egypt. Confirmed
matches and sufficiently scored review candidates are sent with reasons and concerns.
Sparse listings with an unverified technology stack also remain review candidates.
Unverified remote eligibility remains a review concern; remote work alone is not
proof that an employer hires in Egypt. The default mandatory-experience ceiling is
two years and the freshness window is seven days. Missing/unparseable dates and
explicitly stale or unsuitable listings are excluded.

SQLite remembers delivered canonical URLs and known ATS aliases to reduce duplicate
alerts across sources and runs. Telegram delivery is recorded only after Telegram
accepts the message. A network/process failure around delivery can still cause a
repeat; the service does not claim exactly-once delivery.

## Project map

```text
app/
  cli.py             Commands and exit codes
  config.py          Environment and source registry configuration
  discovery.py       Concurrent searches, deduplication, alert delivery
  matching/          Independent eligibility, experience, date, and scoring rules
  sources/           Public source adapters and career-site crawling
  storage.py         Job history and delivery receipts
  telegram.py        Job cards and Telegram transport
  models.py          Shared job data
  urls.py            URL and ATS identity normalization
jobhunter/           python -m jobhunter entry point
data/                Public company-board registry
tests/               Offline regression and architecture checks
docs/                Configuration, sources, architecture, and operations
.github/workflows/   CI and scheduled discovery
```

## Documentation and development

- [Complete repository and file guide](REPOSITORY_GUIDE.md)
- [Documentation index](docs/README.md)
- [Architecture decisions and rationale](docs/decisions/README.md)
- [Configuration](docs/CONFIGURATION.md)
- [Source coverage and extension](docs/SOURCES.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Operations and scheduling](docs/OPERATIONS.md)
- [Development](docs/DEVELOPMENT.md)

```bash
pip install --require-hashes --only-binary :all: -r requirements/dev.lock
pytest -q
python -m ruff check app jobhunter tests
./dev.sh context
./dev.sh verify
```

Python functions, including test helpers, are limited to 20 physical lines, enforced by an architecture
test. Runtime dependencies are HTTPX, Beautiful Soup, and python-dotenv.

## Upgrading from version 4

Version 5 removes submission automation, browser dependencies, candidate profiles,
answer banks, CV files/generation, referral tracking, inbox access, and the web API.
The job database is retained. Existing legacy tables are not dropped, and old
notification timestamps seed the new discovery receipts. Private source documents
and generated CVs are removed from the working tree; Git history is not rewritten.
The alert workflow reuses the existing GitHub environment for Telegram/source secrets
and no longer needs a decryption passphrase, browser, or candidate documents. See the
operations guide before enabling its schedule.
