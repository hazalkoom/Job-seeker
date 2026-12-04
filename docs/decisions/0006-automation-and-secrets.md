# ADR 0006: Separate verification from live delivery and trust state provenance

Status: accepted current design; documented 2026-12-03.

## Context

Pull requests must be testable without production secrets. Notification state affects
duplicate prevention and must not come from arbitrary artifacts.

## Decision

CI runs offline lint/tests and harmless CLI commands. The separate main-branch
workflow owns scheduled discovery and Telegram secrets. Restore only unexpired state
from this repository's main discovery workflow, validate it read-only before use and
publication, and retain valid state even after delivery failure. Never print tokens,
private environment contents, or credential-bearing URLs in diagnostics. Actions job
summaries use fixed allow-listed aggregate fields; missing or malformed reports show
an unavailable result instead of copying report text or candidate details.

## Alternatives and consequences

Running live discovery on pushes would consume provider budgets and risk duplicate
messages or leaked credentials. Trusting any SQLite artifact could import unrelated
history. Workflow provenance and validation reduce these risks but do not replace a
backup. Required check names remain stable because branch protection depends on them.
SonarCloud is an external check, not configured by these workflow files.

## Evidence

`.github/workflows/`, `.github/scripts/validate_history.py`, `.github/scripts/report_summary.py`,
`tests/test_workflow_history.py`, `tests/test_workflow_summary.py`,
`app/sources/common.py`, `.env.example`, and `.gitignore`.
