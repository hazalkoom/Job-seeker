# Source adapters

Source adapters fetch public listings and return `Job` objects. They do not send
Telegram messages, write SQLite, log candidate data, open browsers, or submit forms.
The provider list describes implemented capability, not a guarantee that each
third-party endpoint is currently available or that all its remote jobs accept Egypt.

## Registry and shared files

| File | What it does |
|---|---|
| `__init__.py` | Explicit `PROVIDERS` registry. `source_states()` reports ready/disabled/unconfigured names and prerequisite setting names without importing adapters or exposing values. `enabled_sources()` uses those same states to import enabled fetch callables. |
| `common.py` | GET-only transport, selected HTTP retries, dictionary/list helpers, strict response-list validation for new adapters, normalization, malformed-record isolation, board isolation, and within-source deduplication. Re-exports shared HTML cleanup from `app/text.py`. |
| `feed_xml.py` | Shared validated RSS/Atom entries, namespaced text, alternate links and publication/update date parsing. No network calls. |
| `structured.py` | Finds schema.org `JobPosting` objects in nested JSON-LD structures, reads addresses, and maps public employer/job metadata into `Job`. It does not resolve remote JSON-LD contexts. |
| `README.md` | This adapter and helper inventory. |

## Company-board adapters

Each adapter has a small posting parser, a board reader, and `fetch_jobs()`.
Company/slug pairs come from the CSV registry plus environment overrides.

| File | Provider | Important behavior |
|---|---|---|
| `greenhouse.py` | Greenhouse | Requests board content, prefilters relevant titles, and can fetch a missing description for a fresh listing. Keeps first-published versus updated evidence separate. |
| `lever.py` | Lever | Combines public description sections and lists; maps workplace and commitment fields. Distinguishes creation and update timestamps. |
| `ashby.py` | Ashby | Reads the public posting feed, full descriptions, remote flags, and publication/update fields. |
| `workable.py` | Workable | Reads widget listings and eligible fresh job details. Joins description, requirements, and benefits without application interaction. Keeps every structured worksite and widget/legacy remote flags. |
| `smartrecruiters.py` | SmartRecruiters | Pages company postings, prefilters titles, and follows public detail references for description sections. |
| `recruitee.py` | Recruitee | Reads offers and requirements, builds the public posting URL, and labels short descriptions as summaries. |
| `bamboohr.py` | BambooHR | Reads public careers lists, structured locations, remote indicators, and posting metadata. Missing listing identifiers are discarded. |
| `pinpoint.py` | Pinpoint | Joins full JSON role sections and RSS publication by numeric job ID. Missing RSS dates stay missing; deadline is not publication. Two GETs per board. |
| `teamtailor.py` | Teamtailor | One public RSS GET per tenant; namespaced city/country locations, original item dates and explicit hybrid/onsite/remote status. |
| `breezy.py` | Breezy HR | Reads a public positions feed, workplace metadata, dates, and descriptions. |

A supported adapter can have no configured boards and therefore remain inactive.
See [configuration](../../docs/CONFIGURATION.md) for the exact board variables.

## Public discovery adapters

| File | What it searches and preserves |
|---|---|
| `workingnomads.py` | One GET to the officially linked free subset; preserves provider job URL, `pub_date`, full description and location restrictions. |
| `fourdayweek.py` | Documented v2 API; capped Egypt/general remote queries, full descriptions, original posting dates and versioned job-country allow-lists. Later-page failures retain successful earlier pages and warn. |
| `remoteok.py` | Public RemoteOK JSON feed; skips feed metadata records. |
| `remotive.py` | One public Remotive catalogue GET per cycle; retains full description, publication date, source URL and candidate restrictions. |
| `himalayas.py` | Egypt-filtered, bounded keyword searches. Stops repeated pages and retains structured country/timezone restrictions with presence markers. Uses at most three internal workers. |
| `jobicy.py` | Cursor-paged Jobicy feed, retaining full-description versus excerpt quality. |
| `arbeitnow.py` | Page-limited Arbeitnow listings. A remote flag alone does not establish Egypt eligibility. |
| `european_tech_opportunities.py` | Paged entry-level category metadata. `firstSeenAt` is retained with unverified date semantics, not relabeled as publication. |
| `nomado24.py` | Paged keyword queries and remote/hybrid metadata. Broad aggregator labels and tags do not become proof of worldwide eligibility. |
| `google_jobs.py` | Optional SerpAPI Google Jobs searches. Uses query budgets and rotation, parses relative dates, prefers employer links, and marks descriptions as summaries. Requires an API key and can spend credits. |
| `rss_feeds.py` | Independent RSS/Atom feeds. Prefers alternate links, distinguishes published/updated dates, preserves attribution, and requires explicit remote-location wording before setting eligibility. Explicit item regions take precedence over description inference. |
| `hn_jobs.py` | Public monthly Hacker News hiring-thread comments, with bounded pagination and employer links. Comments remain summary evidence. |
| `career_pages.py` | Configured public career-site crawling. Uses robots.txt, same-host job-link traversal, depth/page/delay limits, and JSON-LD extraction. The two-megabyte parsing limit is checked after the HTTP response is received. |

## Adapter contract

- Normalize provider facts through `normalize_job`; reject malformed records locally.
- Keep original IDs and real job links. Never fabricate a posting date from fetch time.
- Use `date_kind` and `description_quality` honestly; missing values remain unknown.
- Separate worksite location, remote arrangement, and candidate-country restrictions.
- Bound pages, queries, and concurrency; partial board failures must not discard other boards.
- Use public GET interfaces. Login-only, CAPTCHA, and browser workflows are outside scope.
- Add mocked pagination, mapping, date, eligibility, and failure tests with a connector change.

See [source coverage](../../docs/SOURCES.md) and [architecture](../../docs/ARCHITECTURE.md).
