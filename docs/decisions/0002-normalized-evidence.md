# ADR 0002: Normalize jobs and keep qualification deterministic

Status: accepted current design; documented 2026-12-03.

## Context

Providers disagree on descriptions, dates, remote labels, and candidate restrictions.
A remote tag or an updated timestamp is insufficient evidence for a fresh job that
can be performed from Egypt.

## Decision

Adapters produce the shared `Job` value with source identity, original date semantics,
description quality, workplace, and candidate restrictions. Pure matching modules
return reject/match/review decisions with reasons and concerns. Structured restrictions
outrank generic worldwide text. Missing dates are not replaced by collection time;
summary text is not promoted to a full description. Applicant restrictions are checked
before a local worksite shortcut. Backend, frontend and full-stack listings need
role-appropriate primary stack evidence; supporting tools cannot qualify a listing
alone. Unknown or conflicting eligibility remains review-only, while unverified
stacks and tag-only listings cannot enter an alert batch. Core, review and stretch tiers
are derived from quoted experience evidence without changing the shared `Job` or
`classify()` return contract. No model/LLM is needed to classify.

## Alternatives and consequences

Keeping raw provider objects throughout would leak external schemas into every layer.
A single opaque relevance score would hide eligibility uncertainty. Explicit evidence
makes regressions reproducible and Telegram cards explainable, at the cost of mapping
work for each provider. Deduplication keeps the most complete available record rather
than merging contradictory facts into invented evidence. Regional/timezone heuristics
remain imperfect and need focused review as coverage grows.

## Evidence

`app/models.py`, `app/discovery.py`, `app/matching/`, and matching/source regression tests.
