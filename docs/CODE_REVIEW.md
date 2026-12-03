# Code review before source expansion — 2026-12-03

Reviewed after establishing [the coding standards](CODING_STANDARDS.md), before any
production changes in this mission. Baseline: 138 offline tests pass locally on
Python 3.15.2; CI supports Python 3.11 and 3.12. All functions meet the existing
20-line limit. The documentation milestone was verified as Markdown-only.

## Findings selected for this iteration

| Priority | Evidence | Required improvement and regression |
|---|---|---|
| High | `remotive.py` starts twelve keyword requests concurrently on every cycle. Official guidance recommends at most four requests/day. | One catalogue request per cycle; no keyword fan-out. Keep original restrictions, full description and source URL. Document manual runs/retries count too. |
| High | `rules.REGIONAL_ELIGIBILITY` includes GCC, generic European hours, numeric UTC overlap and natively remote. `regional_eligibility` accepts timezone range overlap. | Restrict positive regional proof to actual Egypt-inclusive regions. GCC/timezone/distributed wording alone remains unknown/review. Add negative and positive counterexamples. |
| High | `rss_feeds.py` ignores WWR item `region`, so USA-only jobs can be judged from description worldwide text. | Explicit item location/region evidence must survive parsing and override inferred worldwide evidence. Keep feeds as summary quality. |
| Medium | RSS helpers are embedded in one adapter, but new Teamtailor and Pinpoint readers need the same date/link/XML semantics. | Extract a small public feed helper module with behavior tests; avoid private adapter imports and duplicate date parsing. |
| Medium | New country-aware API data must not be flattened into regex-only eligibility. | Add a versioned explicit country-list contract with unknown/malformed handling; preserve Himalayas semantics. Test exclusion precedence over worldwide text. |
| Medium | Explicit config, registry, `.env.example`, workflow env and docs can drift when adding providers. | Wire each new provider in the same commit and add an offline synchronization regression. Retain stable CI names. |

## Retained design

Keep the thin CLI, explicit provider registry, shared `Job`, deterministic matching,
SQLite additive migrations, canonical identities and post-acceptance receipts. No
server, scheduler framework, plugin architecture, new dependency, candidate profile
or application automation is needed. Existing delivery/history regressions remain.
The small-function rule supports named responsibilities, not an arbitrary helper per
line. Avoid reorganizing unrelated modules while adding sources.

## Follow-up work deliberately outside this patch

- Career response parsing is size-guarded after download; a transport-level streaming
  cap needs a separate transport/retry/HTTP-guard change.
- Historical registry rows are not all certified live; prune/migrate only with dated
  identity evidence, not a single transient error.
- Existing Recruitee creation-date fallback and some older provider schemas deserve
  a dedicated date/remote-location audit. Do not add new defaults through an adapter
  that loses the evidence needed to judge them.
- Settings are import-time frozen values; replacing them with dependency injection
  throughout would be broader than this source expansion. New helpers should remain
  easy to monkeypatch and follow current ownership.

Each selected finding must receive a focused offline regression and a small commit.

## Additional finding from real payload smoke review

Workable widget records use `telecommuting`, while the old parser only inspected
`telecommute`; it also discarded secondary structured worksite locations. Preserve
both remote flags and every supplied city/country before adding the new employers.
Focused synthetic tests cover this schema correction as its own small commit.
