# ADR 0005: Keep small responsibilities and reproducible offline checks

Status: accepted current design; documented 2026-12-03.

## Context

The user requires a smaller understandable codebase with functions only a few lines
long. Provider integration needs regression coverage without flaky internet calls.

## Decision

Cap every Python function/test/helper at 20 physical lines, including signatures and
docstrings. Extract meaningful helpers; do not use compressed statements or opaque
expressions to evade the rule. Use Ruff format/check with a 120-character target and
Python 3.11 compatibility. Keep behavior tests offline with synthetic jobs and temporary
SQLite. Hash-lock dependencies and install wheels only in CI and production.

## Alternatives and consequences

A line cap alone cannot ensure clarity; excessive tiny forwarding helpers can hurt it.
Organize by responsibility and keep mappings declarative. Live smoke probes belong in
review/research, not required unit tests. Existing HTTPX guards cover transports used
by current adapters and must be extended if a new transport is introduced. Locked
inputs require deliberate updates but keep Python 3.11/3.12 installs reproducible.

## Evidence

`pyproject.toml`, `tests/test_architecture.py`, `tests/conftest.py`, requirement inputs
and locks, and `.github/workflows/ci.yml`.
