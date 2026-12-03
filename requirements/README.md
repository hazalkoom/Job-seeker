# Reproducible dependency locks

| File | What it does |
|---|---|
| `runtime.lock` | Exact runtime and transitive versions with distribution hashes and Python/platform markers. Used by the scheduled discovery workflow. |
| `dev.lock` | Runtime-compatible development resolution, including pytest and Ruff. Used by CI and local development. |
| `README.md` | This dependency-maintenance guide. |

Human-maintained constraints live one level above: `requirements.txt` declares the
three runtime libraries; `requirements-dev.txt` includes those plus test/lint tools.
The locks are generated, not edited package by package. They keep CI and production
reproducible and allow hash-checked, wheel-only installation without setup-script builds.
They support the project's Python 3.11+ baseline; CI exercises 3.11 and 3.12.

```bash
pip install --require-hashes --only-binary :all: -r requirements/runtime.lock
pip install --require-hashes --only-binary :all: -r requirements/dev.lock
```

Change the input constraints first, regenerate both locks using the commands in
[development](../docs/DEVELOPMENT.md), and run the suite and CI matrix. The development
resolution is constrained by the runtime lock to avoid testing different runtime
packages from those deployed. Do not commit virtual environments or package caches.
