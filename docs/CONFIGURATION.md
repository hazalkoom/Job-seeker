# Configuration

Copy `.env.example` to `.env`. Process environment variables override `.env`.
`JOBHUNTER_ENV_FILE` selects another dotenv file; `/dev/null` disables local dotenv
loading, which CI and the scheduled workflow use. Never commit credentials.

## Delivery and matching

| Variable | Default | Purpose |
|---|---:|---|
| `TELEGRAM_BOT_TOKEN` | empty | Bot token; required for delivery |
| `TELEGRAM_CHAT_ID` | empty | Destination chat; required for delivery |
| `MAX_ALERTS_PER_RUN` | 30 | At most this many successfully delivered job cards (1–100) |
| `MAX_STRETCH_ALERTS_PER_RUN` | 5 | Stretch-card cap per run (0–5), always limited by `MAX_ALERTS_PER_RUN` |
| `MIN_MATCH_SCORE` | 70 | Minimum confirmed-match score |
| `NOTIFY_REVIEW_CANDIDATES` | true | Include review candidates with clear concern labels |
| `REVIEW_MIN_SCORE` | 60 | Minimum score for a review card |
| `MAX_REQUIRED_EXPERIENCE_YEARS` | 2 | Mandatory professional-experience ceiling |
| `MAX_POSTING_AGE_DAYS` | 7 | Freshness window |
| `REQUIRE_FULL_DESCRIPTION_FOR_MATCH` | true | Snippets/metadata require review |
| `ALLOW_REGIONAL_EMEA` | true | Accept explicit Egypt-inclusive regional eligibility |
| `DATABASE_PATH` | root `jobs.sqlite3` | SQLite discovery history |

The role/technology preferences are explicit patterns in `app/matching/rules.py`.
They target backend, frontend and full-stack development with role-appropriate stack
evidence. Supporting tools such as SQL, Linux and testing cannot qualify a role alone.
Standalone QA, support, DevOps, mobile, data/ML and AI/workflow-specialist titles remain
excluded. Changing a numeric threshold does not remove these preferences.

The normal mandatory-experience ceiling remains two years. The separate stretch cap
only limits eligible wider-range and qualifying mid-level cards; it does not raise the
normal experience ceiling. Set `MAX_STRETCH_ALERTS_PER_RUN=0` to disable stretch alerts.

## Discovery limits

| Variable | Default | Bounds/meaning |
|---|---:|---|
| `REQUEST_TIMEOUT_SECONDS` | 18 | HTTP request timeout |
| `SOURCE_WORKERS` | 4 | Concurrent connector workers, 1–8 |
| `SOURCE_MAX_PAGES` | 3 | Paged sources, 1–10 pages |
| `CAREER_PAGE_DEPTH` | 2 | Link depth from a configured seed, 0–4 |
| `CAREER_PAGE_LIMIT` | 20 | Maximum visited URLs per career site, 1–100 |
| `CAREER_PAGE_DELAY_SECONDS` | 1 | Minimum crawler delay; robots crawl-delay may increase it |
| `EUROPEAN_TECH_OPPORTUNITIES_MAX_PAGES` | 3 | Per category, 1–10 |
| `NOMADO24_MAX_PAGES` | 2 | Per query, 1–5 |
| `NOMADO24_LANGUAGE` | en | Provider language filter |
| `NOMADO24_SEARCH_TERMS` | entry-level terms | Semicolon-separated searches |

`CAREER_PAGES=Company|https://example.com/careers;Other|https://other.example/jobs`
adds public crawl seeds. `RSS_FEEDS=Label|URL;Label|URL` replaces the built-in feed
list (Python.org, Real Work From Anywhere, WWR backend/full-stack, Startup Jobs).
An empty feed value uses the built-ins; use `ENABLE_RSS_FEEDS=false` to disable.

## ATS registry and toggles

`data/ats_companies.csv` uses `ats,slug,company,remote_friendly,egypt_presence`.
The last two columns are registry notes, not proof of eligibility for a particular
listing. Existing entries are preserved during cleanup.

Additional boards can be supplied as `Company:slug;Company:slug` through
`GREENHOUSE_BOARDS`, `LEVER_SITES`, `ASHBY_BOARDS`, `WORKABLE_ACCOUNTS`,
`SMARTRECRUITERS_COMPANIES`, `RECRUITEE_COMPANIES`, `BAMBOOHR_COMPANIES`,
`BREEZY_COMPANIES`, `TEAMTAILOR_COMPANIES`, and `PINPOINT_BOARDS`.
Environment entries override a duplicate registry slug.

Each connector has `ENABLE_<UPPERCASE_MODULE_NAME>`, defaulting to true. Examples:
`ENABLE_GREENHOUSE=false`, `ENABLE_HN_JOBS=false`, `ENABLE_GOOGLE_JOBS=false`.
A connector requiring boards, feeds, career seeds, or an API key is active only when
that configuration exists. `python -m jobhunter sources` lists active connectors.

## Optional Google Jobs

`SERPAPI_API_KEY` enables Google Jobs. `GOOGLE_JOBS_FIXED_QUERY` is used once daily;
`GOOGLE_JOBS_ROTATING_QUERIES` supplies semicolon-separated searches for other slots.
`GOOGLE_JOBS_QUERIES_PER_RUN` defaults to 1, with a maximum of 10. Increasing it spends
more API credits, including on dry runs. Rotation uses six-hour UTC slots; the Cairo
workflow schedule is separate. Searches explicitly mentioning Egyptian cities use
Egypt targeting; worldwide queries do not inherit that restriction.

## Additional public APIs and employer feeds

`ENABLE_FOURDAYWEEK` defaults to true. It performs Egypt-filtered and general remote
queries, each capped by `SOURCE_MAX_PAGES` (100 records/page), with repeated-page
termination and cross-query deduplication. Company-wide worldwide flags are not
job-country evidence. Publication can be delayed by the provider up to 48 hours.

`ENABLE_WORKINGNOMADS` defaults to true and makes one public-subset GET per cycle.
It needs no key and does not access premium jobs. Its remote label alone never
proves worldwide eligibility; provider candidate-location text is retained.

`TEAMTAILOR_COMPANIES` uses `Company:subdomain` pairs and supplements registry rows.
`ENABLE_TEAMTAILOR` defaults to true. Each board costs one RSS GET per cycle; worksite
locations remain distinct from explicit candidate-country restrictions.

`PINPOINT_BOARDS` uses `Company:subdomain` pairs and supplements registry rows.
`ENABLE_PINPOINT` defaults to true. Two GETs fetch JSON metadata and RSS publication
evidence per tenant. Only exact job-ID joins receive a date; unmatched posts remain
undated and fail freshness. Pinpoint deadlines are never treated as posting dates.
