# Test suite

The suite runs offline with temporary databases and mocked provider responses.
`conftest.py` selects `/dev/null` for dotenv loading before importing application
configuration and blocks HTTPX `get`/`post`, default sync/async transports and DNS/TCP connection
primitives. Client/AsyncClient, urllib and raw TCP paths therefore fail immediately;
mocked HTTP transports remain usable.
No real Telegram credentials or live source requests are needed.

| File or folder | What it verifies |
|---|---|
| `conftest.py` | Autouse HTTP/DNS/TCP guard, isolated SQLite fixture, and synthetic `Job` factory. |
| `test_architecture.py` | Twenty-line function limit across application, entry points, tests, and GitHub helpers; browser/server dependency exclusions; POST ownership; obsolete-module and CV exclusions. |
| `test_configuration.py` | Ensures all provider flags/prerequisites reach scheduled runs and new public settings have examples and docs. |
| `test_documentation.py` | Requires folder guides, immediate-file inventories and resolvable local Markdown links; external URLs are never fetched. |
| `test_dev_tools.py` | Synthetic Git workspaces isolated from inherited Git controls/configuration and fake commands verify context/change summaries, optional ripgrep with grep fallback, full/focused selection, dotenv isolation and fail-fast offline development checks. |
| `test_diagnostics.py` | Credential/URL/job-text omission, shared source activation, read-only SQLite health/counts, absent/corrupt/legacy/incompatible history and bounded SQL work. |
| `test_cli.py` | Dispatch, dry-run intent, exit codes, safe error hints, run ID/duration, application-only verbose logging, and rejection of removed submission arguments. |
| `test_discovery.py` | Source isolation/status/timing and diagnostic redaction, best-evidence deduplication, dry-run side effects, delivery retries/receipts, alert limits, requalification, and stale-queue starvation regression. |
| `test_offline.py` | Alternate HTTP clients, urllib, DNS, direct TCP and working MockTransport fixtures. |
| `test_registry.py` | Public board registry uniqueness, valid tenants/providers and verified Egyptian board loading. |
| `test_storage.py` | Additive legacy migration, required legacy timestamps, imported notification receipts, no creation on read-only lookup, no new reject-row bloat, and alias filtering before limits. |
| `test_telegram.py` | HTML escaping, review labels, manual links, rejection handling, bounded retry behavior with malformed/nonfinite delay metadata, safe progress and Telegram-only posting. |
| `test_text.py` | HTML script/style removal, experience paragraph separation, and long remote-location separator regressions. |
| `test_workflow_history.py` | Read-only acceptance of valid history and rejection of missing, corrupt, or unrelated SQLite snapshots. |
| `test_workflow_summary.py` | Fixed-category report summaries, failed-delivery counts, and safe unavailable output for missing, malformed, outside-workspace, symlink-loop and deeply nested reports. |
| [`matching/`](matching/README.md) | Pure qualification and scoring behavior. |
| [`sources/`](sources/README.md) | Provider/feed/page parsing and request budgets. |
| `README.md` | This suite inventory and fixture guide. |

Run `pytest -q` or the full verification commands in [development](../docs/DEVELOPMENT.md).
Production behavior belongs in fixtures/assertions, not live network-dependent tests.
Put each new provider's mapping, date, geography, pagination, and failure cases beside
its source tests. Split reusable arrangements from assertions to keep functions small.
