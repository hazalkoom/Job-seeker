# Matching package

This package decides whether a normalized listing is a `match`, `review`, or
`reject`. It performs no HTTP requests, sends no messages, and writes no history.

| File | Responsibility and important interfaces |
|---|---|
| `__init__.py` | Public exports: `classify` and `is_relevant_title`. |
| `engine.py` | Coordinates title, skill, work-rights, experience, location, freshness, and quality checks. `Evidence` holds a single decision's reasons and concerns; `classify(Job)` returns status, score, reasons, and concerns. |
| `rules.py` | Declarative target/excluded roles, technologies, seniority, language, city, country, and regional patterns. Preferences belong here rather than inside source adapters. |
| `dates.py` | `parse_date` handles ISO timestamps and epoch seconds/milliseconds; naive timestamps are treated as UTC. `posting_age` checks the configured freshness window and rejects missing, invalid, or unexpectedly future dates. |
| `eligibility.py` | Separates workplace location from permission to work from Egypt. Explicit restrictions and versioned explicit country lists and structured Himalayas country/timezone fields take priority over broad worldwide language. |
| `experience.py` | Extracts quoted mandatory/preferred experience mentions. `ExperienceAssessment` keeps evidence and separate maxima; required ranges use the upper bound. HTML paragraphs remain separate when parsing raw descriptions. |
| `scoring.py` | Scores role alignment, technologies, entry-level wording, and location. Applies role-specific ceilings so support and secondary frontend roles do not outrank the strongest backend matches by accident. |
| `README.md` | This file-by-file package guide. |

## Decision flow

`classify` first checks hard title exclusions, finds skill evidence, then applies
work-rights, mandatory-experience, location, and freshness checks. Quality concerns
and entry-level clarity determine whether a surviving listing is confirmed or
needs review. A high score never overrides an explicit rejection.

A remote label is workplace evidence, not worldwide eligibility. Missing original
dates, incomplete descriptions, and uncertain hiring geography remain distinguishable.
Sparse relevant titles can enter review with an explicitly unverified stack; they
do not become confirmed matches merely because their title sounds relevant.

The code has heuristic limits: regex rules are not a complete language interpreter,
and regional/timezone wording must be interpreted carefully. Changes need both
positive and counterexample tests in the matching suite under `tests/matching/`.

See [architecture](../../docs/ARCHITECTURE.md) for the whole pipeline. New source
adapters must preserve evidence instead of embedding their own matching policies.

`countries:v1:` followed by a JSON country-name/code list means an explicit applicant
allow-list. Egypt/EG permits; a nonempty concrete list excluding Egypt blocks. Empty,
malformed or unsupported versions stay unknown. Ordinary timezone overlap and GCC
labels never establish permission to hire from Egypt.

Plain-text source country/region restrictions use the complete recognized country
and region catalogue before worldwide prose is considered. Europe, North America
and Japan-only listings therefore cannot become matches from generic remote text.
