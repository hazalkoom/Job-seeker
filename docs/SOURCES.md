# Sources and deeper coverage

| Connector | Public interface | Coverage |
|---|---|---|
| Greenhouse | Board API and job details | Registered company boards |
| Lever | Posting API | Registered company sites |
| Ashby | Posting API | Registered job boards |
| Workable | Widget API and job details | Registered accounts |
| SmartRecruiters | Paged postings and public detail references | Registered companies |
| Recruitee | Offers API | Configured companies |
| BambooHR | Careers listings | Configured companies |
| Pinpoint | Public JSON metadata plus RSS publication dates | Configured employer boards |
| Teamtailor | Public RSS with location namespace | Configured company tenants |
| Breezy | Public positions feed | Configured companies |
| Working Nomads | Officially linked public JSON subset | Remote roles with listing-level location evidence |
| 4dayweek | Documented paged v2 API | Egypt and general remote jobs; structured country evidence |
| RemoteOK | JSON feed | Remote roles |
| Remotive | One public catalogue request per cycle | Remote development roles |
| Himalayas | Egypt-filtered searches | Remote roles with structured restrictions |
| Jobicy | Cursor-paged feed | Remote roles |
| Arbeitnow | Paged job-board feed | International roles |
| European Tech Opportunities | Paged category queries | Internships/new-grad roles; metadata only |
| Nomado24 | Paged keyword queries | European remote/hybrid listings; metadata only |
| Google Jobs | Optional SerpAPI searches | Query-driven web-wide job discovery |
| RSS/Atom | Configured feeds | Built-in remote feeds plus user additions |
| Hacker News | Monthly hiring-thread comments | Employer links from public hiring posts |
| Career pages | Bounded HTML/JSON-LD crawl | Configured public websites |

The eight ATS adapters are implemented even when a provider has no shipped registry
entries. This is connector capability, not a promise of live coverage of every ATS.
Company boards are configurable, not an automatically maintained internet index.

For deeper coverage, add verified company slugs and public career seeds, add RSS
feeds, increase relevant page budgets, and expand rotating queries. Raise SerpAPI
query budgets only if its cost is acceptable. Keep the posting/experience/eligibility
filters aligned with the roles you actually want.

Career crawling follows same-host links containing job/career/position/opening
terms. It extracts schema.org JobPosting objects, including nested JSON-LD graphs.
It does not render JavaScript, index arbitrary text pages, follow login/application
forms, or crawl unrelated hosts. Add an employer's actual career host as a separate
seed when its main website links to another domain.

Descriptions and date evidence retain their provider quality. A summary cannot
silently become a full description; an update date cannot silently become an original
posting date. An endpoint returning no results is different from an endpoint failing;
source-level failures appear in run reports. Some providers can partially fail a board
or query while still returning useful results, with a warning on stderr.

## Add a connector

1. Add a module in `app/sources/` with a `fetch_jobs()` function returning `list[Job]`.
2. Use shared GET-only transport and `normalize_job`; keep parsers and page readers small.
3. Register its name and optional required setting in `PROVIDERS`.
4. Add its `enable_<name>` setting and document any configuration or request budget.
5. Add mocked source, date, pagination, and failure tests. Tests must not use live HTTP.

Never infer worldwide eligibility merely because a company has global customers or
a provider calls a role remote. Do not infer a current posting date from scrape time.

Remotive recommends at most four API requests/day and requires source credit plus a
link to its listing. The adapter uses one catalogue GET per cycle; the four scheduled
cycles fit that guidance. Retries and extra manual/dry runs count too. Avoid extra
Remotive-enabled runs; set `ENABLE_REMOTIVE=false` when repeating diagnostics.

Default RSS coverage adds Python.org Jobs and Real Work From Anywhere to the existing
WWR backend/full-stack and Startup Jobs feeds. Python.org mixes onsite/remote jobs;
Real Work From Anywhere identifies a remote feed, not universal hiring permission.
All generic feeds remain summary-quality evidence and preserve item publication dates.
Set `RSS_FEEDS` to replace defaults or `ENABLE_RSS_FEEDS=false` to disable them.
