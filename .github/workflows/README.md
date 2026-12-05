# GitHub Actions workflows

| File | What it does |
|---|---|
| `ci.yml` | Checks main pushes, pull requests, and manual CI dispatches. Preserves required check names `Workflow lint`, `Python 3.11`, and `Python 3.12`; uses checksum-verified actionlint, hashed wheel-only dependencies, Ruff, strict full-suite offline tests, explicit collection inventory, CLI smoke checks, and seven-day JUnit/inventory artifacts. |
| `job-hunter.yml` | Main-branch discovery and Telegram delivery, manually or on the enabled 06:00/18:00 Africa/Cairo schedule. Scheduled runs require `JOBHUNTER_SCHEDULE_ENABLED=true`. Maps current source/filter/budget settings and the bounded stretch-alert cap, preserves the existing environment secret scope, restores trusted notification history, validates SQLite, writes a safe aggregate Actions summary, and uploads state/reports. |
| `README.md` | This workflow-file guide. |

The discovery workflow has no push trigger. CI does not search live job sources or
send Telegram messages. SonarCloud is an external repository check, not another
workflow file in this folder. Stable required-check names are part of the merge contract.
CI shares shell/Python and workflow lint commands with the root `dev.sh` helper;
test collection, full-suite execution and evidence upload remain explicit steps.
CLI smoke checks include `doctor` against a temporary missing-history path.

Only unexpired discovery-state artifacts from this repository's main-branch discovery
workflow are restored, including the current run on reruns. Old application snapshots
are ignored. State is validated before use and before publication; a failed delivery
can still publish a valid ledger so accepted messages are not forgotten.

See [GitHub automation](../README.md), [history validator](../scripts/README.md),
and [operations](../../docs/OPERATIONS.md).
