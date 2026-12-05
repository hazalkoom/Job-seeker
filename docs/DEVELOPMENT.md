# Development

Read [the coding standards](CODING_STANDARDS.md), [agent rules](../AGENTS.md),
and the relevant folder guide before changing implementation.

```bash
pip install --require-hashes --only-binary :all: -r requirements/dev.lock
pytest -q
python -m ruff check app jobhunter tests .github/scripts run_once.py
python -m ruff format --check app jobhunter tests .github/scripts run_once.py
```

## Investigation and shared checks

Run `./dev.sh help` for the small development entry point. It changes to the
repository directory, disables dotenv loading and never searches jobs or sends
Telegram. It requires Bash, Git, standard `grep` and the installed development
dependencies. Ripgrep is preferred when available, with no mandatory install.

```bash
./dev.sh context app/discovery.py app/storage.py
./dev.sh changes main
./dev.sh check tests/test_discovery.py -k pending
./dev.sh check
./dev.sh verify
```

`context` reads Git state and outlines imports/definitions with `rg` (or `grep` when
ripgrep is absent), without executing the inspected modules. It defaults to
CLI/discovery/storage and prints the reading
map. `changes` separates commits since the base's merge point from staged/unstaged
statistics and untracked names; it does not print diff contents or environment values.
These summaries guide investigation; inspect full relevant code/diffs before editing.

`check` always checks Bash syntax and Python lint/format. With no arguments it runs
the complete suite once. With pytest arguments it first runs architecture/documentation
guards, then passes those arguments unchanged to pytest. `verify` adds `pip check`,
CLI help/source-list/doctor smoke commands and actionlint. The doctor smoke uses a
temporary missing-history path. It fails at the first failed check;
it never substitutes a partial suite when a tool is missing. To use executables outside
PATH: `PYTHON=/path/to/python ACTIONLINT=/path/to/actionlint ./dev.sh verify`.

`./dev.sh lint` and `./dev.sh workflows` are also used by CI. Install the checksum-verified
actionlint version specified in CI before full local verification; the wrapper applies
CI's narrow exception for its older validator's schedule-timezone syntax support.

CI runs those checks on Python 3.11 and 3.12 for main-branch pushes and all pull requests.
Feature branches use PR checks instead of duplicate push/PR matrix runs.
The stable check names are `Python 3.11`, `Python 3.12`, and `Workflow lint`;
workflow syntax is checked with actionlint. JUnit results and the complete collection inventory are retained for seven days. It does not install Chromium or run live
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

## Test collection and CI evidence

Pytest enforces strict configuration and marker validation locally and in CI, and
unexpectedly passing xfail tests fail the suite. CI explicitly collects `tests/` and
runs the complete suite once per Python version, including source, matching,
configuration, registry, folder inventory and local-link regressions. Collection
output identifies every selected test; JUnit records executed outcomes. Both files
are uploaded even after a failing test step when available.

```bash
python -m pytest --collect-only -q tests
python -m pytest -q tests --durations=10 --junitxml=test-results/junit.xml
```

No new test dependency is needed. Tests guard default HTTPX transports and common
in-process DNS/TCP entry points; use explicit fake responses or `httpx.MockTransport`
when exercising a real HTTP client. Do not enable live network to fix a unit test.

Development-tool tests use temporary Git repositories, discard inherited `GIT_*`
controls and disable user/system Git configuration in their subprocesses. A user's
Git directory, hooks, signing or custom configuration must not redirect synthetic
fixtures or make them depend on the developer's machine.

## Debugging without exposing requests

Source failures use safe source names, exception classes and optional HTTP status;
never add raw exception strings, request URLs, response bodies or settings dumps.
`--verbose` enables only application progress, including monotonic source durations.
CLI JSON and stderr logs share a run ID; see [operations](OPERATIONS.md) for live-search
diagnostics. Unit tests can capture these events with pytest's `caplog` and replace
`monotonic` with a deterministic clock, without contacting a provider or sleeping.
`python -m jobhunter doctor` provides safe local readiness and read-only history
diagnostics. Its network-free checks use temporary SQLite in tests, including a
deterministically exhausted SQL progress budget and proof that writes are rejected.
