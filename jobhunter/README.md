# CLI package wrapper

| File | What it does |
|---|---|
| `__init__.py` | Declares the CLI wrapper package. |
| `__main__.py` | Calls `app.cli.main()` for `python -m jobhunter` and returns its exit status. |
| `README.md` | This entry-point guide. |

Business logic stays in `app/`; this package is intentionally thin. The root
`run_once.py` file is a compatibility wrapper that forwards arguments to the same
CLI's `run` command. It is not a second runner implementation.

```bash
python -m jobhunter --help
python -m jobhunter sources
python -m jobhunter doctor
python -m jobhunter run --dry-run
python -m jobhunter run
python -m jobhunter jobs --status match --limit 20
```

`run` and `run --dry-run` perform searches. `sources` lists configured connectors,
`doctor` inspects local readiness/history without requests or migrations, and `jobs`
reads history. Dry runs perform real public GET requests without
persistence or Telegram. SerpAPI credits can be consumed by either search mode
if enabled.

See [the CLI implementation](../app/cli.py) and [operations](../docs/OPERATIONS.md).
