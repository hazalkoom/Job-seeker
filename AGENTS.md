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

## Investigation and verification shortcuts

- Start with `./dev.sh context [specific Python files]` for Git state, reading links
  and import/symbol outlines; use `rg` for focused call-site exploration.
- `./dev.sh changes [base]` summarizes committed, staged, unstaged and untracked
  work separately. Inspect the actual diff before committing only your own files.
- Use `./dev.sh check tests/test_relevant.py` for lint/format, architecture/document
  guards and focused tests. `./dev.sh verify` runs the complete local verification.
  See [development](docs/DEVELOPMENT.md) for executable overrides and prerequisites.
- Create a dedicated branch before editing; keep coherent conventional commits.
  Push only after testing and review when authorized. Never infer permission to merge.
- `run` and `run --dry-run` both contact live providers. Neither is an offline check.
- `python -m jobhunter doctor` inspects local configuration presence and history
  without network or migrations. It omits secret values, URLs and job content.
