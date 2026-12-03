#!/usr/bin/env bash
# Offline development helpers; application operations remain in python -m jobhunter.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

export JOBHUNTER_ENV_FILE=/dev/null PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0
python_bin="${PYTHON:-python3}"
python_paths=(app jobhunter tests .github/scripts run_once.py)

usage() {
    cat <<'HELP'
Usage: ./dev.sh COMMAND [arguments]
  context [files...]       Git state, reading map and Python import/symbol outline
  changes [base=main]      Committed, staged, unstaged and untracked change summaries
  lint                    Shell syntax, Ruff lint and formatting checks
  check [pytest args...]   Lint and full suite, or guards followed by selected tests
  workflows               actionlint with the documented schedule-key exception
  verify                  Full checks, pip check, harmless CLI smoke and actionlint

No command searches jobs, sends Telegram, loads .env or changes application history.
Set PYTHON or ACTIONLINT to an executable path when it is not on PATH.
HELP
}

context() {
    git status --short --branch
    printf '\nRead first: AGENTS.md, docs/CODING_STANDARDS.md, relevant folder README\n'
    printf 'Flow: app/cli.py -> app/discovery.py -> sources/matching/storage/telegram\n'
    printf 'Guides: docs/ARCHITECTURE.md, docs/DEVELOPMENT.md, docs/OPERATIONS.md\n'
    printf 'Decisions: docs/decisions/README.md; inventories: REPOSITORY_GUIDE.md\n'
    printf '\nImports and symbols (use rg or grep for call sites and implementations):\n'
    if [[ $# -eq 0 ]]; then
        set -- app/cli.py app/discovery.py app/storage.py
    fi
    local pattern='^(async )?def |^class |^(from|import) '
    if command -v rg >/dev/null 2>&1; then
        rg -nH "$pattern" -- "$@" || [[ $? -eq 1 ]]
    else
        grep -nHE "$pattern" -- "$@" || [[ $? -eq 1 ]]
    fi
}

changes() {
    if [[ $# -gt 1 ]]; then
        usage >&2
        return 2
    fi
    local base fork
    base=$(git rev-parse --verify --end-of-options "${1:-main}^{commit}")
    fork=$(git merge-base "$base" HEAD)
    printf 'Committed since %s (merge base %s):\n' "${1:-main}" "$fork"
    git --no-pager log --oneline "$fork..HEAD"
    git --no-pager diff --stat "$fork" HEAD --
    printf '\nStaged:\n'
    git --no-pager diff --cached --stat --
    printf '\nUnstaged:\n'
    git --no-pager diff --stat --
    printf '\nWorking tree (including untracked names):\n'
    git status --short
}

lint() {
    bash -n dev.sh
    "$python_bin" -m ruff check "${python_paths[@]}"
    "$python_bin" -m ruff format --check "${python_paths[@]}"
}

check() {
    lint
    if [[ $# -gt 0 ]]; then
        "$python_bin" -m pytest -q tests/test_architecture.py tests/test_documentation.py
        "$python_bin" -m pytest -q "$@"
    else
        "$python_bin" -m pytest -q tests
    fi
}

workflows() {
    # The pinned CI actionlint 1.7.7 predates GitHub's schedule timezone key.
    "${ACTIONLINT:-actionlint}" \
        -ignore 'element of "schedule" section must be mapping and must contain one key "cron"'
}

verify() (
    check
    "$python_bin" -m pip check
    "$python_bin" -m jobhunter --help
    "$python_bin" -m jobhunter sources
    smoke_dir=$(mktemp -d)
    trap 'rmdir -- "$smoke_dir"' EXIT
    DATABASE_PATH="$smoke_dir/missing.sqlite3" "$python_bin" -m jobhunter doctor
    workflows
)

task="${1:-help}"
if [[ $# -gt 0 ]]; then shift; fi
case "$task" in
    context|changes|check) "$task" "$@" ;;
    lint|workflows|verify)
        if [[ $# -gt 0 ]]; then usage >&2; exit 2; fi
        "$task"
        ;;
    help|-h|--help) usage ;;
    *) usage >&2; exit 2 ;;
esac
