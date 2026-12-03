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
python -m jobhunter run --dry-run
python -m jobhunter run
python -m jobhunter jobs --status match --limit 20
```

Only the last two search commands perform a search; `sources` lists configured
connectors, and `jobs` reads history. More precisely, `run` searches, while its
`--dry-run` variant previews a real public search without persistence or Telegram.
SerpAPI credits can be consumed by either search mode if enabled.

See [the CLI implementation](../app/cli.py) and [operations](../docs/OPERATIONS.md).
