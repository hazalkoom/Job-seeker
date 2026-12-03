# ADR 0004: Use explicit public GET adapters with bounded work

Status: accepted current design; documented 2026-12-03.

## Context

Broad coverage must remain understandable and polite to public providers. Sources
fail independently, impose restrictions, and sometimes require JavaScript or login.

## Decision

Use explicit registry entries and small provider adapters with shared public GET
transport. Only Telegram sends production POST requests. Keep source workers,
provider pagination, retries, career traversal depth/pages/delay bounded. Career
crawling follows robots.txt and same-host links; it does not bypass gates or render
JavaScript. Add a new dependency or provider only for demonstrated coverage.

## Alternatives and consequences

A universal browser scraper or unrestricted crawler would cost more resources, hide
provider changes, and expand access risks. Explicit adapters are easier to mock and
repair, but require maintenance and do not cover every internet site. The existing
career parser limits parsing size after download, not network response bytes. A
public endpoint's existence alone does not establish permission or Egypt eligibility.

## Evidence

`app/sources/__init__.py`, `common.py`, `career_pages.py`, the adapters, source tests,
and the POST ownership check in `tests/test_architecture.py`.
