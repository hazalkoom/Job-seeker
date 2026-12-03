# Development

Read [the coding standards](CODING_STANDARDS.md), [agent rules](../AGENTS.md),
and the relevant folder guide before changing implementation.

```bash
pip install --require-hashes --only-binary :all: -r requirements/dev.lock
pytest -q
python -m ruff check app jobhunter tests .github/scripts run_once.py
python -m ruff format --check app jobhunter tests .github/scripts run_once.py
```

CI runs those checks on Python 3.11 and 3.12 for pushes and pull requests.
The stable check names are `Python 3.11`, `Python 3.12`, and `Workflow lint`;
workflow syntax is checked with actionlint. JUnit results are retained for seven days. It does not install Chromium or run live
job searches. Tests isolate dotenv configuration and block HTTPX GET/POST plus in-process DNS/TCP
connection primitives. Alternate HTTP clients and urllib cannot silently access the
network; explicit mocked transports remain supported. Tests use temporary SQLite
databases and synthetic provider responses.

Keep one purpose per module. Sources own provider-specific fetching and parsing;
matching owns qualification; discovery coordinates; storage owns persistence;
Telegram owns delivery. Only Telegram may issue an outbound POST request. Do not
reintroduce candidate profiles, application automation, or CV dependencies.

Python functions and test helpers must be no longer than 20 physical lines, including the signature
and docstring. An AST-based test checks every function under `app/`, `jobhunter/`, and `tests/`, `.github/scripts/`, plus `run_once.py`.
Split responsibilities into named helpers rather than compressing unrelated statements
onto one line. Declarative mappings and rule lists can remain outside functions.

Source tests should check field normalization, date semantics, eligibility preservation,
pagination limits, and partial failures. Delivery tests should check receipt timing,
retries, duplicates, and failed sends. Keep meaningful matching regressions when
reorganizing code. The test suite is deliberately about discovery and delivery.

The project keeps the small `run_once.py` entry point for existing local search
schedules. New commands belong in `app/cli.py`; adding a new feature is not a reason
to create another overlapping operational script.

Dependency ranges live in `requirements.txt` and `requirements-dev.txt`. The compact
`requirements/*.lock` files pin transitive versions and hashes for Python 3.11+;
CI and production install those files with source builds disabled. To refresh them:

```bash
uv pip compile requirements.txt --python-version 3.11 --universal --generate-hashes --no-annotate --no-header --no-build -o requirements/runtime.lock
uv pip compile requirements-dev.txt -c requirements/runtime.lock --python-version 3.11 --universal --generate-hashes --no-annotate --no-header --no-build -o requirements/dev.lock
```
