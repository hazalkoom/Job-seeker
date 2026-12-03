# Architecture decisions

These records were written on 2026-12-03 to document the **current design**. Rationale
is reconstructed from current code, tests, and accepted user requirements; these are
not claims that a historical design meeting or earlier ADR existed.

Each record states context, decision, alternatives, consequences, and implementation
evidence. Change them when a contract changes; record a superseding decision when a
major direction changes. Research proposals are not accepted architecture decisions.

| File | Current decision |
|---|---|
| `README.md` | This index and decision-record convention. |
| [0001-discovery-only.md](0001-discovery-only.md) | Keep discovery and manual application separate. |
| [0002-normalized-evidence.md](0002-normalized-evidence.md) | Normalize jobs and keep qualification deterministic. |
| [0003-history-and-delivery.md](0003-history-and-delivery.md) | Use SQLite and acknowledge at-least-once delivery. |
| [0004-public-source-boundaries.md](0004-public-source-boundaries.md) | Use explicit public GET adapters with bounded work. |
| [0005-small-functions-and-tests.md](0005-small-functions-and-tests.md) | Keep small responsibilities and reproducible offline checks. |
| [0006-automation-and-secrets.md](0006-automation-and-secrets.md) | Separate verification from live delivery and trust state provenance. |
