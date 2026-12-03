# Public discovery data

| File | What it does |
|---|---|
| `ats_companies.csv` | Company-board targets loaded by `app/config.py`. Rows select an implemented ATS adapter, a public board slug, and a display company. |
| `README.md` | This data-format and provenance guide. |

The current CSV columns are `ats,slug,company,remote_friendly,egypt_presence`.
`ats`, `slug`, and `company` drive loading; the final two columns are notes and are
not eligibility evidence for an individual job. The shipped 109 entries are targets,
not a claim that all boards are live or that every role accepts Egypt.

Use the provider's actual public board slug. Registry rows supplement corresponding
environment board lists; duplicate slugs are merged case-insensitively, with an
environment entry taking precedence. Never store credentials, candidate facts, CVs,
delivery state, or paid API keys here. The default local SQLite file is outside this
folder and git-ignored; Actions uses the ignored `state/` folder.

A source addition needs evidence of the public employer/provider URL and a real
response sample or documented schema. A provider-wide remote label is insufficient
to mark a job eligible from Egypt. Verify geography again on each listing.

See [source adapters](../app/sources/README.md), [configuration](../docs/CONFIGURATION.md),
and [source coverage](../docs/SOURCES.md).

Twelve additions were verified on 2026-12-03: seven Workable employers, three
Pinpoint tenants and two Teamtailor tenants. Each had explicit Egyptian job locations
in its saved public response. These are board checks, not a guarantee of current
junior/fresh/eligible vacancies. [Research and endpoint evidence](../docs/research/README.md)
explain missing dates, empty legacy boards and rejected guesses.
