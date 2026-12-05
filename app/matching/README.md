# Matching package

This package decides whether a normalized listing is a `match`, `review`, or
`reject`. It performs no HTTP requests, sends no messages, and writes no history.

| File | Responsibility and important interfaces |
|---|---|
| `__init__.py` | Public exports: `classify` and `is_relevant_title`. |
| `engine.py` | Coordinates title, stack, work-rights, experience, location, freshness, and quality checks. `Evidence` holds a single decision's reasons and concerns; `classify(Job)` returns status, score, reasons, and concerns. |
| `qualification.py` | Identifies backend/frontend/full-stack role families, supported primary stack evidence, unsupported mandatory stack requirements, and nearby framework gaps. |
| `priority.py` | Assigns core/review/stretch tiers, canonical identities and deterministic experience-first selection ranks shared by preview and delivery. |
| `rules.py` | Declarative target/excluded roles, technologies, seniority, language, city, country, and regional patterns. Preferences belong here rather than inside source adapters. |
| `dates.py` | `parse_date` handles ISO timestamps and epoch seconds/milliseconds; naive timestamps are treated as UTC. `posting_age` checks the configured freshness window and rejects missing, invalid, or unexpectedly future dates. |
| `eligibility.py` | Separates workplace location from permission to work from Egypt. Explicit restrictions and versioned explicit country lists and structured country/timezone fields take priority over local-office shortcuts and broad worldwide language. Unknown or conflicting eligibility stays review-only. |
| `experience.py` | Extracts quoted mandatory/preferred experience mentions and open-ended minimums. `ExperienceAssessment` preserves evidence and separate maxima; HTML paragraphs remain separate when parsing raw descriptions. |
| `scoring.py` | Scores role alignment, technologies, entry-level wording, and location. Applies role-specific ceilings so secondary frontend evidence does not outrank stronger backend matches by accident. |
| `README.md` | This file-by-file package guide. |

## Decision flow

`classify` first checks role and stack evidence, then applies applicant restrictions,
experience, workplace location, freshness, and description-quality checks. Quality
concerns and entry-level clarity determine whether a surviving listing is confirmed
or needs review. A high score never overrides an explicit rejection.

Backend listings need Node.js/Express or Python/Django/FastAPI evidence; frontend
listings need Angular, React, or JavaScript/TypeScript with HTML/CSS. Full-stack roles
need evidence from both sides. Supporting tools alone do not qualify a listing.
Unsupported stacks in the title require an explicit supported-stack alternative tied
to the same opening; incidental mentions and alternatives for other teams or projects
do not qualify it.

Mandatory stack and framework checks preserve dots inside technology names, including
`.NET` and `Next.js`, while keeping separate mandatory and optional clauses distinct.

Within eligible alerts, bounded wider experience and qualifying mid-level titles are
stretch tier, including when another requirement asks for one year or less. Junior
roles with unstated years remain review tier. Explicit no-experience or at-most-one-year
requirements precede the normal two-year ceiling, then unstated years, then stretch.
That experience order applies before stack strength, review concerns and role family.
Every mandatory experience mention contributes to the priority, while aggregate tier
labels stay unchanged.

A remote label is workplace evidence, not worldwide eligibility. Missing original
dates, incomplete descriptions, and uncertain hiring geography remain distinguishable.
Strong summaries can enter review when primary stack and eligibility are supported;
tag-only and unverified-stack listings cannot enter alert batches.

The code has heuristic limits: regex rules are not a complete language interpreter,
and regional/timezone wording must be interpreted carefully. Changes need both
positive and counterexample tests in the matching suite under `tests/matching/`.

See [architecture](../../docs/ARCHITECTURE.md) for the whole pipeline. New source
adapters must preserve evidence instead of embedding their own matching policies.

`countries:v1:` followed by a JSON country-name/code list means an explicit applicant
allow-list. Egypt/EG permits; a nonempty concrete list excluding Egypt blocks. Empty,
malformed or unsupported versions stay unknown, including for Cairo worksites. Ordinary
timezone overlap and GCC labels never establish permission to hire from Egypt.

Egypt-inclusive regional proof requires a source region label, checked independently
in location and eligibility fields, or wording explicitly connecting applicants,
hiring or remote work to EMEA, MENA, Africa or the Middle East.
Customer markets, headquarters and timezone overlap remain unknown eligibility,
including when they appear in source location or eligibility fields.

Plain-text source country/region restrictions use the complete recognized country
and region catalogue before worldwide prose is considered. Europe, North America
and Japan-only listings therefore cannot become matches from generic remote text.
