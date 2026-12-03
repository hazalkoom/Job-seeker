# ADR 0001: Keep discovery and manual application separate

Status: accepted current design; documented 2026-12-03.

## Context

The accepted product is a personal job search and Telegram alert service. Earlier
submission, candidate profile, browser, and CV features obscured that purpose and
increased the operational/security burden.

## Decision

Discover public listings, explain their relevance, and send manual-application links.
Do not submit applications, tailor/store CVs, log in as a candidate, or add a web server.
The thin CLI is the single operational interface; the legacy runner delegates to it.

## Alternatives and consequences

An application bot or dashboard could automate more steps but would require private
candidate data, provider-specific forms, and a larger support surface. Manual applying
keeps decisions with the user and removes those dependencies. Discovering a job does
not guarantee its availability, suitability, or acceptance of an application.

## Evidence

`app/cli.py`, `app/telegram.py`, `jobhunter/__main__.py`, `run_once.py`, and
`tests/test_architecture.py` implement/enforce this scope.
