# Development workflow review — 2026-12-03

Baseline: clean `main` at `b47558e`, 250 passing offline tests on local Python 3.15.2.
Work proceeds on `chore/agent-development-workflow`. CI supports Python 3.11/3.12.

## Findings and implementation order

1. Verification commands are repeated in documentation and CI. Add a small Bash
   entry point using existing Git, ripgrep, Ruff, pytest and actionlint. Context and
   change summaries must not import the application, read secrets or contact sources.
2. Source reports expose exception class but omit HTTP status; successful/failed
   source durations are unavailable. CLI local-error logging prints raw exceptions.
   Add bounded, sanitized diagnostics and opt-in application progress logging while
   leaving third-party HTTP logging at warning level. Correlate CLI runs with IDs.
3. Operators cannot inspect configuration readiness and SQLite health together
   without running a search or assembling commands. Add a read-only, network-free
   `doctor` command with allow-listed output and missing/corrupt/legacy-state tests.
4. Telegram retry handling trusts the shape and numeric value of `retry_after`.
   Malformed retry metadata can abort a run. Preserve the three-attempt/60-second
   budgets with safe fallback delays and offline regression coverage.

Each item is a separate documented, tested commit. Review the final diff, run the
full offline/lint/format/workflow checks and push the feature branch after review.

## Architecture retained

Public GET adapters return normalized `Job` values; pure matching qualifies evidence;
discovery coordinates bounded workers; SQLite owns additive history/receipts; only
Telegram sends POST requests. There is no service process needing a health endpoint,
browser, new provider, scheduler framework or dependency-injection rewrite here.
Existing evidence semantics, alert policy and production schedule remain authoritative.

## Verification approach

Use synthetic Git workspaces and fake executables for development-tool tests,
mock source failures and clocks for observability, temporary SQLite for diagnostics,
and synthetic Telegram responses for retries. Never use a live discovery or delivery
cycle as verification. The final outcome is recorded after implementation.

## Completed increments

- Development helper and shared CI lint: 261 offline tests pass on Python 3.12.8;
  Ruff lint/format, Bash syntax, dependency compatibility, harmless CLI smoke checks
  and checksum-verified actionlint 1.7.7 pass. Eleven new helper tests use temporary
  workspaces and fake Python/actionlint commands; no job search or delivery occurred.
- Source/CLI observability: focused CLI/discovery tests and architecture/documentation
  guards pass on Python 3.12. Safe HTTP status reporting, worker timing, command-error
  redaction and a standalone correlated stdout/stderr run are covered. HTTP library
  INFO logs remain disabled when application verbose mode is enabled.
- Read-only doctor: 290 offline tests and complete verification pass on Python 3.12.8.
  New tests cover safe configuration/version output, shared source activation, healthy,
  missing, legacy, unrelated and corrupt SQLite, rejected writes and bounded SQL work.
  Local and CI smoke commands use a temporary missing-history path.
- Telegram reliability: the new regression first reproduced an `AttributeError` on
  malformed rate-limit metadata. Safe numeric/finite parsing now preserves bounded
  backoff and delivery failure reporting. Tests cover missing/string/list/null/NaN/
  infinity/oversized/negative/numeric-string delays, three-attempt exhaustion and
  pending rows with no premature receipt. All 303 offline tests and full verification
  pass on Python 3.12.8.

## Final review follow-up

A clean exported checkout passed all 303 tests and preserved the executable helper;
full verification also passed on Python 3.15.2. Review then reproduced a test-fixture
failure with inherited `GIT_DIR=/dev/null`. Synthetic Git subprocesses now discard
inherited Git controls and ignore system/global configuration. Regression cases cover
redirected Git directories and injected bare-repository configuration, without changing
the user's real Git configuration or the development helper's normal Git behavior.

## Final local outcome

Implementation review completed at `f3ae61c`; all 305 tests pass on Python 3.12.8 and
3.15.2. Full Python 3.12 verification passes Bash syntax, Ruff lint/format, strict
offline tests, dependency compatibility, harmless CLI smoke checks and actionlint.
Explicit collection reports 305 tests. Architecture/function-size and local Markdown
link/folder-inventory guards pass. The branch diff contains no runtime dependency,
provider membership or eligibility policy changes, credentials or history artifacts. Production
scheduling and discovery delivery were not used for verification.

The clean exported checkout check established independence from ignored local files
and preserved Git executable mode. The later test-only Git isolation fix also passes
under an externally poisoned `GIT_DIR`; user Git configuration is untouched.

Remaining work is deliberately bounded: settings still parse at import time, so
malformed numeric configuration can prevent `doctor` startup; the career crawler's
size guard still runs after download rather than enforcing a streaming transport cap.
Public endpoint availability and historical registry accuracy require separate dated,
bounded research. Offline tests and local source activation are not online certification.
No architectural framework, server, browser or new provider was added.

Publication uses the dedicated feature branch after local review. GitHub's normal CI
workflow can be dispatched against that branch for Python 3.11/3.12 evidence; it is
separate from the production discovery workflow. GitHub run results and the final
user-facing report identify the actual published head and remote check outcomes.

## Remote CI portability follow-up

Offline CI run `47163197354` on `3cfb235` passed workflow lint but found three context
test failures in each Python job: the runner lacks ripgrep (302 tests still passed
per job). Context inspection now prefers ripgrep and falls back to standard `grep`.
Controlled-PATH regressions cover valid code, a file with no symbols and a missing
file without ripgrep. This removes a mandatory developer/runner tool dependency;
the offline suite does not skip the failing cases or install another CI package.
Follow-up local verification passes all 308 tests on Python 3.12.8 and 3.15.2, plus
full lint/format/dependency/smoke/workflow checks. The published follow-up head is
rechecked through the same offline GitHub CI workflow.
