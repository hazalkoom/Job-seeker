# GitHub automation

`workflows/ci.yml` checks main-branch pushes, all pull requests, and manual CI dispatches.
Feature-branch pushes are covered by their pull request to avoid duplicate matrix runs. It keeps
the protected-branch check names `Workflow lint`, `Python 3.11`, and `Python 3.12`.
Python jobs install the hash-locked, wheel-only development requirements, run Ruff and the
complete offline suite (including all new source, matching, configuration, registry
and documentation tests), exercise the CLI without searching, and retain JUnit plus
the collected-test inventory for seven days. Explicit Bash pipefail preserves
collection failures when output is copied with `tee`. Workflow lint uses a checksum-verified actionlint release. SonarCloud remains
an external repository check; this folder does not change its settings.

`workflows/job-hunter.yml` runs discovery and Telegram delivery on `main`, manually
or on the enabled Cairo schedule. It has no push trigger, browser installation,
candidate documents, or submission steps. Existing `job-hunter-production` environment
secrets remain usable. Source toggles, company lists, matching filters, alert limits
and search budgets are mapped explicitly from repository/environment variables. The
Actions summary contains fixed aggregate classifications, tiers, delivery counts and
failures; it does not copy report text or candidate details.

Discovery state comes only from unexpired `job-discovery-state` artifacts belonging
to this repository's main-branch discovery workflow. Current-run artifacts are usable
on reruns. A read-only SQLite check validates integrity and required discovery tables
before use and before upload, including when Telegram delivery fails. Old application
state artifacts are not used. Expired or deleted history can cause repeat alerts.

See [operations](../docs/OPERATIONS.md) for secrets, scheduling, and recovery behavior,
and [development](../docs/DEVELOPMENT.md) for local verification commands.

## Folder inventory

- `README.md`: this automation overview.
- [workflows/](workflows/README.md): every workflow and its execution boundaries.
- [scripts/](scripts/README.md): workflow helper files and their validation contract.

See the [repository guide](../REPOSITORY_GUIDE.md) for application ownership.
