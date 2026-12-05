# Repository guide

Start with [README.md](README.md) for setup. This index covers project-owned tracked
files; each folder guide describes its immediate files and links to its children.
Names are ownership boundaries, not separate services.

## Root files

| File | Purpose |
|---|---|
| `AGENTS.md` | Binding repository work rules and standard verification. |
| `README.md` | Product scope, quick start, commands, and documentation links. |
| `REPOSITORY_GUIDE.md` | This file inventory and ownership map. |
| `CHANGELOG.md` | Release-level behavior and migration notes. |
| `VERSION` | Current application version; no runtime behavior. |
| `.env.example` | Documented example settings without live credentials. |
| `.gitignore` | Keeps secrets, local state, generated reports, environments, and caches out of Git. |
| `pyproject.toml` | Ruff target/format settings and pytest discovery configuration. |
| `requirements.txt` | Direct runtime dependency constraints. |
| `requirements-dev.txt` | Development dependency constraints, including runtime inputs. |
| `run_once.py` | Compatibility entry point delegating to the CLI run command. |
| `dev.sh` | Offline context/change summaries, focused/full verification and shared workflow lint commands. |

## Folder ownership

| Folder | Owner and guide |
|---|---|
| [app/](app/README.md) | Application orchestration, configuration, models, history, delivery, text/URL helpers. |
| [app/matching/](app/matching/README.md) | Deterministic qualification, evidence, dates, experience, and score rules. |
| [app/sources/](app/sources/README.md) | Public source adapters, bounded GET transport, feeds and career-page parsing. |
| [jobhunter/](jobhunter/README.md) | Thin `python -m jobhunter` wrapper. |
| [data/](data/README.md) | Public employer-board registry; contains no candidate profiles. |
| [requirements/](requirements/README.md) | Hash-locked, reproducible runtime/development installations. |
| [tests/](tests/README.md) | Offline regression and architecture tests with synthetic fixtures. |
| [tests/matching/](tests/matching/README.md) | Matching/eligibility regressions. |
| [tests/sources/](tests/sources/README.md) | Source normalization, pagination, transport, and failure regressions. |
| [docs/](docs/README.md) | User/operator/developer documentation and architecture decisions. |
| [docs/research/](docs/research/README.md) | Dated public-source evidence and endpoint audit. |
| [docs/decisions/](docs/decisions/README.md) | Current design rationale and trade-offs. |
| [.github/](.github/README.md) | GitHub automation ownership and navigation. |
| [.github/workflows/](.github/workflows/README.md) | CI and scheduled discovery definitions. |
| [.github/scripts/](.github/scripts/README.md) | Read-only discovery-history validation. |

## Excluded local infrastructure

Git internals, agent/tool configuration (`.git`, `.agents`, `.codex`, `.aws`), virtual
environments, caches, ignored runtime state, downloaded reports, and secrets are not
application source folders. Do not document credential contents, add README files
inside third-party environments, or commit those directories. SQLite history is
operational data, not a fixture. Legacy tables remain intact during migration.

New project folders require their own README and an entry in their parent's guide.
When adding/removing a file, update its folder inventory in the same commit.
