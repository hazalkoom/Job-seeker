# Source research

| File | Contents |
|---|---|
| `README.md` | This evidence index and reproduction cautions. |
| [SOURCE_RESEARCH_2026-12-03.md](SOURCE_RESEARCH_2026-12-03.md) | Provider decisions, access conditions, data semantics, and selection rationale. |
| [endpoint-audit.csv](endpoint-audit.csv) | 132 observed HTTP results: 129 source/access probes and three final help-link checks, including unsuccessful guesses. |

Research used bounded public GETs with four workers, 12–15 second request timeouts,
and 4–5 MB research response guards. It did not run the app, contact Telegram, log in,
submit forms, or access private candidate data. Raw response bodies remain outside
the repo; the audit stores only metadata and counts. A truncated response is not a
successful schema validation. An empty live board is not evidence of active coverage.

HTTP results are observations from this network on this date, not permanent uptime
or permission guarantees. 404s may indicate stale domains or incorrect leads rather
than a provider that has no API. Recheck official interfaces before implementation
or future expansion. Automated production polling must respect provider conditions.
