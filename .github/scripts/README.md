# GitHub workflow helpers

| File | What it does |
|---|---|
| `validate_history.py` | Read-only CLI validation of a SQLite snapshot. `validate(Path)` requires `PRAGMA quick_check` to succeed and both `jobs` and `discovery_receipts` tables to exist. It does not create, migrate, repair, or decrypt databases. |
| `report_summary.py` | Writes allow-listed classification, tier, delivery and failure counts to the GitHub Actions step summary. It reads only reports resolving within the workspace; missing, malformed, outside, oversized, symlink-loop or excessively nested reports produce a fixed unavailable message. Report text, URLs and candidate details are never copied. |
| `README.md` | This helper-file guide. |

```bash
python .github/scripts/validate_history.py state/jobs.sqlite3
python .github/scripts/report_summary.py logs/discovery-report.json
```

The workflow calls this before trusting restored state and again before uploading
state, including after an unsuccessful delivery cycle. Missing/corrupt/unrelated
files fail validation rather than silently resetting duplicate-prevention history.
The history validator and summary renderer are covered by `tests/test_workflow_history.py`,
`tests/test_workflow_summary.py`, and the function-size guard.

See [workflow files](../workflows/README.md) and [operations](../../docs/OPERATIONS.md).
