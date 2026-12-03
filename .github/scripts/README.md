# GitHub workflow helpers

| File | What it does |
|---|---|
| `validate_history.py` | Read-only CLI validation of a SQLite snapshot. `validate(Path)` requires `PRAGMA quick_check` to succeed and both `jobs` and `discovery_receipts` tables to exist. It does not create, migrate, repair, or decrypt databases. |
| `README.md` | This helper-file guide. |

```bash
python .github/scripts/validate_history.py state/jobs.sqlite3
```

The workflow calls this before trusting restored state and again before uploading
state, including after an unsuccessful delivery cycle. Missing/corrupt/unrelated
files fail validation rather than silently resetting duplicate-prevention history.
The helper is covered by `tests/test_workflow_history.py` and the function-size guard.

See [workflow files](../workflows/README.md) and [operations](../../docs/OPERATIONS.md).
