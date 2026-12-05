# Matching regression tests

| File | Coverage |
|---|---|
| `test_engine.py` | Target titles, excluded stacks/roles, mandatory experience limits, local and worldwide remote jobs, publication freshness, seniority, and US restrictions. |
| `test_eligibility.py` | Structured country/timezone restrictions, missing fields, conflicts, foreign residency requirements, explicit regional hiring versus headquarters/customer/timezone context, and Himalayas Egypt search filtering. |
| `test_evidence.py` | Required versus preferred years, range upper bounds, quoted evidence, snippet/metadata uncertainty, company-age counterexamples, spelled-out years, and degree non-rejection. |
| `test_roles.py` | AI-application roles, optional coding-tool signals, local areas, US requirements versus preferences, and worldwide/customer/office counterexamples. |
| `test_precision_rules.py` | Supported primary stacks, dotted mandatory stack/framework names, role exclusions, combined mandatory experience tiers, explicit entry-experience priority before stack strength, framework gaps, and shared candidate priority. |
| `test_scoring.py` | Strong backend scores, Angular versus secondary React full-stack ranking, frontend ceilings, and standalone support exclusions. |
| `README.md` | This pure-matching test inventory. |

Synthetic listings use current timestamps when freshness is relevant. Do not turn
missing dates or vague remote wording into a passing fixture merely to increase
matches. Every eligibility expansion needs a rejection counterexample.

See [matching implementation](../../app/matching/README.md) and [suite guide](../README.md).
