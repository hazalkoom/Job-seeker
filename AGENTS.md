# Repository working rules

Read [CODING_STANDARDS.md](docs/CODING_STANDARDS.md), the relevant folder README,
and [architecture decisions](docs/decisions/README.md) before changing code.

- Scope is public job discovery and personal Telegram alerts for manual application.
  Never add CV/profile handling, submissions, browsers, or a server.
- Source adapters return `Job` objects using shared public GET transport. They never
  write history, send messages, or run matching policy. Only Telegram may POST.
- Every Python function/test/helper is at most 20 physical lines. No code-golf,
  semicolon packing, clever side-effect comprehensions, or meaningless wrappers.
- Preserve publication semantics, full-versus-summary quality, country restrictions,
  source URLs, and uncertainty. No date fabrication or remote-to-worldwide inference.
- Keep requests, pagination, workers, retries, and crawler traversal bounded; honor
  provider access and polling conditions. Never bypass login, CAPTCHAs, or robots.
- Tests are offline and synthetic. Run focused tests plus architecture/lint checks
  for every code step, then the full suite/formatter/workflow checks before publishing.
- Keep a README/file inventory in every project-owned folder. Update configuration,
  source docs, workflow variable mappings and tests together with changed contracts.
- Make one small coherent commit per documented/refactored/tested change. Do not
  bundle unrelated cleanup, rewrite history, or commit credentials/runtime artifacts.
- Preserve user changes, additive SQLite migrations, and stable CI check names.
- Research public interfaces before adding a provider; maintain the dated evidence.

This file is binding guidance for future agents, not an approval gate. Carry out work
already authorized by the user. No parallel agents are required by these rules.
