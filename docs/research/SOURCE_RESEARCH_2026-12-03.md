# Public job-source research — 2026-12-03

## Scope and method

The target is jobs in Egypt and remote roles whose listing evidence permits working
from Egypt. Coverage is expanded by provider APIs, employer boards and feeds; it is
not a claim to search every website. See [the full probe ledger](endpoint-audit.csv)
for actual endpoints, response counts, failures and truncation. Search-engine leads
were checked against official provider pages and direct public responses.

No scrape-time dates, office-country-to-worldwide inference, login bypass, browser
rendering, or premium-data unlocking is acceptable. Broad company coverage is not
proof that a specific job is eligible or junior. The matcher remains the final gate.

## Selected interfaces

| Provider | Official/public evidence | Observed schema and constraints | Implementation decision |
|---|---|---|---|
| 4dayweek | [Developer documentation](https://4dayweek.io/developers), GET `/api/v2/jobs`; live Egypt/remote query returned 3 of 11 records. | No auth; documented 60 requests/minute/IP; up to 48-hour publication delay. `posted_at`, full `description`, `url`, job `locations`, `work_arrangement`, `has_more`. Page size max 100. Link credit requested. | Add paged adapter, Egypt remote query plus unfiltered-country remote query for worldwide/unspecified listings. Bound pages, preserve location restrictions, retain provider URL and attribution. Do not use its locked internal `/api/jobs`. |
| Working Nomads | Homepage footer directly links [public API](https://www.workingnomads.com/api/exposed_jobs/); endpoint returned 38 records. [Terms](https://www.workingnomads.com/terms-and-conditions) distinguish free/premium access and prohibit competing/commercial misuse. | No auth for exposed subset; no published pagination/rate contract found. `pub_date`, full `description`, company, title, location, source URL. Most recent sample country list excluded Egypt. | One public-subset GET per run; never access premium listings. Keep location text and original URL. Personal Telegram use only; no redistribution product. Reassess terms before other deployment. |
| Pinpoint | [Vendor public JSON feed](https://workwithus.pinpointhq.com/postings.json); employer `/postings.json` and `/jobs.rss` both live for inDrive, Tabby and Money Fellows. | JSON gives full description/requirements/benefits, workplace, location, posting URL, `job.id`, but **no posting date**. RSS supplies `pubDate` and `/jobs/{job.id}` links. RSS counts differ from JSON. No auth or documented quota observed. | Join RSS dates to JSON by numeric job ID, never by fuzzy title. Missing RSS date remains missing. Two GETs per board; no per-job fetches. Preserve employer location, including province; deadline is not publication. |
| Teamtailor | [Published employer RSS](https://propertyfinder.teamtailor.com/jobs.rss); Incision and Property Finder `/jobs.rss` returned 4 and 40 entries. | No auth; RSS `pubDate`, full description, `remoteStatus`, namespaced country/city locations and company fields. No general quota found. | Add typed RSS adapter preserving all structured locations and hybrid/onsite status. Do not treat headquarters or mentions of worldwide customers as applicant permission. |
| Python.org | [Official jobs page](https://www.python.org/jobs/) advertises [RSS](https://www.python.org/jobs/feed/rss/), which returned jobs with per-item publication dates. | No auth; descriptions/location appear in feed text; no universal candidate-country schema. Mixed onsite and remote roles. | Add feed to defaults; retain summary-quality classification and eligibility uncertainty. |
| Real Work From Anywhere | [Official feeds page](https://www.realworkfromanywhere.com/rss-feeds) and live `/rss.xml`. | No auth; per-item dates and descriptions, provider links. Site-wide anywhere claim is not individual permission. | Add default RSS feed with remote arrangement, never automatic worldwide eligibility from its label. |
| DjangoJobs | Homepage advertises live `/feed.xml`; feed includes job namespace and full descriptions. | No auth; publication meaning may be aggregator publication, with generated summaries elsewhere on the site. Structured namespaced fields need careful preservation. | Record as follow-up; do not add a generic parser that discards its country/remote metadata or upgrades summary/date evidence. |

No selected interface uses a paid key. Default alert schedules should stay at four
runs/day; manual reruns count against provider polling guidance too. The shared
transport can retry temporary HTTP statuses, so the request estimates above exclude
retries. No minimum freshness or alert count is guaranteed.

## Verified employer additions and useful migration findings

The ledger contains tenant probes, including empty boards and incorrect leads. Ship
only nonempty boards with an identified employer and Egyptian listings or explicit
regional/remote evidence. Additions use existing connectors wherever possible:

- Workable: FlapKap, Integrant, CEQUENS, InnovationTeam, Lucidya, Gathern and PetroApp
  returned explicit Egyptian job locations. Counts were 1, 29, 12, 80, 51, 8 and 36
  respectively across all countries. These counts include unsuitable/stale/nontechnical
  roles and must not be advertised as matches.
- Pinpoint: inDrive, Tabby and Money Fellows have live JSON/RSS pairs; Tabby and Money
  Fellows include Cairo listings. Empty legacy Money Fellows Workable results do not
  cover the live Pinpoint board.
- Teamtailor: Incision and Property Finder include Egyptian locations. All other
  countries on those boards remain restricted by the same matching rules.
- Existing-adapter remote leads: TestGorilla, Camunda and Bitfinex returned live feeds.
  Check individual candidate-country evidence before shipping registry entries.
  Plane's live board is primarily location-specific; a working endpoint alone is not
  sufficient justification for an Egypt-targeted default.

The old Greenhouse slug `remote` is General Assembly Remote Jobs, **not** Remote the
employer; do not add it under the wrong company. Several famous employer guesses
were 404s. These failures are kept in the ledger so they do not become speculative
registry rows. Existing 97 rows were not all revalidated by this study and remain
historical targets rather than certified live boards.

## Access-limited, deferred or rejected leads

| Lead | Evidence/constraint | Decision |
|---|---|---|
| Remotive (existing) | [Official API rules](https://github.com/remotive-com/remote-jobs-api): at most four recommended requests/day; more than two/minute may be blocked. Source link/credit required, public data delayed 24 hours. The baseline adapter at research time launched twelve queries per run; the implementation now makes one catalogue GET. | Replace query fan-out with one catalogue GET, preserve descriptions/restrictions/attribution. Four scheduled runs fit guidance; extra manual runs/retries can exceed it. |
| We Work Remotely (existing) | Programming feed is live and exposes per-item `region` such as USA Only. Existing parser discards that field. | Preserve explicit item region before expanding feeds. Broad programming feed overlaps existing backend/full-stack feeds, so no redundant default needed. |
| Personio | Personio XML integration is a research lead. Tested help-article and sample tenant URLs returned 404; no live relevant schema was validated. | Defer until a live relevant board and defensible original-publication evidence are verified. Creation time, if supplied, is not posting time. |
| Get on Board | Live public category API returned full role sections and pagination; third-party redistribution rules require separate verification. | Defer; Latin America focus and reuse/retention obligations need a separate fit review. |
| The Muse | Documented legacy public API lead returned 404 from this network. | No adapter based on stale docs. |
| Jobspresso | Guessed RSS was 404; homepage-discovered feed returned a comments feed with zero job items and a 2017 build date. | Exclude these endpoints; RSS-shaped XML alone is not a job source. |
| WUZZUF | [robots.txt](https://wuzzuf.net/robots.txt) permits some search/reference use but blocks query/filter parameter paths and specific bots. | Do not build a search scraper that crosses these restrictions. Individually permitted public job pages remain a possible career-page research lead. |
| Bayt | [robots.txt](https://www.bayt.com/robots.txt) disallows job-search/filter paths. | No search crawler; use an approved interface if one becomes available. |
| Jooble / Workday | Common search interfaces require POST, credentials, or both. | Outside current public-GET adapter contract; do not silently relax it. |
| LinkedIn / Indeed / Glassdoor / Wellfound | No verified unrestricted public interface selected for this app. | No login, anti-bot bypass, or scraping claims. Optional configured search-engine discovery remains separate. |
| Adzuna / Careerjet / USAJOBS / Reed / Adzuna country variants | Credentialled/partner, country-specific, or otherwise unverified for Egypt in this study. | Research leads only; no guessed URLs or new secrets added. |

## Eligibility cautions for implementation

Job-level structured countries must outrank marketing text and employer HQ. A location
list excluding Egypt cannot be rescued by an EMEA/worldwide sentence. GCC is not an
Egypt-inclusive region. Timezone overlap alone does not prove a right to hire a
candidate in Egypt. Preserve uncertainty as a review concern. Where source semantics
are office locations rather than applicant-country restrictions, do not relabel them
as verified hiring countries. A mixed-country board is still valuable for its Egyptian
jobs even when its overseas jobs are rejected.

## Final documentation-link verification

The ledger contains 132 observations: 129 source/feed/tenant/access probes and three
follow-up provider-help-link checks. All three help-article guesses returned 404;
those links were removed or replaced above with verified public feed endpoints.
Their failure is not evidence that the working Pinpoint/Teamtailor feeds are absent.
