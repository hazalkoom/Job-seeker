# Source and transport tests

| File | Coverage |
|---|---|
| `test_career_pages.py` | Nested JSON-LD, real employer/date/country preservation, robots restrictions, same-host traversal, page limits, and application/login-link exclusions. |
| `test_workable.py` | Actual widget `telecommuting`/legacy flags, secondary Egyptian locations and unverified creation dates. |
| `test_workingnomads.py` | One free-subset request, original evidence, country precedence, missing fields and malformed/empty payloads. |
| `test_fourdayweek.py` | Job-country precedence, publication semantics, bounded/repeated pagination, duplicate queries, partial-page retention and visible total provider failures. |
| `test_google_jobs.py` | Query rotation/budgets, ISO publication-date handling, and preference for employer links. |
| `test_himalayas.py` | Published versus updated/missing dates, bounded pagination, repeated-page termination, and Egypt filtering. |
| `test_international.py` | European Tech Opportunities and Nomado24 field mapping, uncertain geography, provider pagination, query/category failures, source registration, and attribution. |
| `test_remotive.py` | Single-request polling budget, field fidelity, malformed-feed failures and valid empty catalogues. |
| `test_pinpoint.py` | Exact JSON/RSS job-ID joins, custom hosts, original dates, missing identity/date, request count and partial/total tenant failures. |
| `test_teamtailor.py` | Namespaced locations, full descriptions, workplace fidelity, per-item dates, employer identity and board-failure isolation. |
| `test_rss.py` | RSS/Atom date/link semantics, independent feed failures, redacted diagnostics, worldwide versus remote-only evidence, and avoidance of feed-label employer guesses, explicit-region precedence and rejection of HTML masquerading as feeds. |
| `test_transport.py` | GET-only shared transport and retries for selected temporary HTTP statuses. |
| `README.md` | This adapter-test inventory. |

Tests replace provider responses rather than reaching real endpoints. Small synthetic
payloads should retain the structural fields that control mapping, publication
semantics, and country eligibility. A live source probe is separate research/operations
work; it does not belong in the normal test suite.

See [adapter inventory](../../app/sources/README.md) and [suite guide](../README.md).
