"""Exercise the offline development entry point in synthetic workspaces."""

import os
from pathlib import Path
import shutil
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]
FAKE_PYTHON = """#!/usr/bin/env bash
printf '<%s>' "$@" >> "$DEV_CALLS"
printf '|%s|%s\n' "$JOBHUNTER_ENV_FILE" "$PYTHONDONTWRITEBYTECODE" >> "$DEV_CALLS"
if [[ "$*" == *"${FAIL_COMMAND:-__never__}"* ]]; then exit 9; fi
"""


@pytest.fixture
def dev_workspace(tmp_path):
    shutil.copyfile(ROOT / "dev.sh", tmp_path / "dev.sh")
    for name in ("python-fake", "actionlint-fake"):
        executable = tmp_path / name
        executable.write_text(FAKE_PYTHON)
        executable.chmod(0o755)
    return tmp_path


def _git_environment():
    return {
        **{name: value for name, value in os.environ.items() if not name.startswith("GIT_")},
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }


def _run_dev(workspace, *args, fail="__never__"):
    environment = {
        **_git_environment(),
        "PYTHON": str(workspace / "python-fake"),
        "ACTIONLINT": str(workspace / "actionlint-fake"),
        "DEV_CALLS": str(workspace / "calls.txt"),
        "FAIL_COMMAND": fail,
        "JOBHUNTER_ENV_FILE": str(workspace / ".env"),
    }
    return subprocess.run(
        ["bash", str(workspace / "dev.sh"), *args],
        cwd=workspace.parent,
        env=environment,
        text=True,
        capture_output=True,
        timeout=15,
    )


def _git(workspace, *args):
    return subprocess.run(
        ["git", "-C", str(workspace), *args],
        env=_git_environment(),
        check=True,
        text=True,
        capture_output=True,
        timeout=15,
    ).stdout


@pytest.fixture
def dev_repository(dev_workspace):
    _git(dev_workspace, "init", "-q", "-b", "main")
    (dev_workspace / "example.py").write_text("def example():\n    return 'private-value'\n")
    _git(dev_workspace, "add", "example.py")
    _git(dev_workspace, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "base")
    _git(dev_workspace, "switch", "-c", "feature")
    return dev_workspace


def test_focused_checks_run_guards_and_preserve_pytest_arguments(dev_workspace):
    result = _run_dev(dev_workspace, "check", "tests/test_cli.py", "-k", "sources or failures")
    assert result.returncode == 0, result.stderr
    calls = (dev_workspace / "calls.txt").read_text().splitlines()
    assert len(calls) == 4
    assert "<tests/test_architecture.py><tests/test_documentation.py>" in calls[2]
    assert calls[3] == "<-m><pytest><-q><tests/test_cli.py><-k><sources or failures>|/dev/null|1"


def test_default_check_runs_the_complete_suite_once(dev_workspace):
    assert _run_dev(dev_workspace, "check").returncode == 0
    calls = (dev_workspace / "calls.txt").read_text().splitlines()
    assert len(calls) == 3 and calls[-1] == "<-m><pytest><-q><tests>|/dev/null|1"


def test_failed_lint_stops_verification_before_tests_and_smoke_commands(dev_workspace):
    result = _run_dev(dev_workspace, "verify", fail="ruff check")
    assert result.returncode == 9
    assert len((dev_workspace / "calls.txt").read_text().splitlines()) == 1


def test_verification_uses_only_harmless_cli_smoke_commands_and_checks_workflows(dev_workspace):
    assert _run_dev(dev_workspace, "verify").returncode == 0
    calls = (dev_workspace / "calls.txt").read_text()
    assert "<jobhunter><--help>" in calls and "<jobhunter><sources>" in calls
    assert "<jobhunter><doctor>" in calls
    assert "<jobhunter><run>" not in calls and "<-m><pip><check>" in calls
    assert calls.splitlines()[-1].startswith("<-ignore>")


def test_workflow_failure_fails_full_verification(dev_workspace):
    assert _run_dev(dev_workspace, "verify", fail="-ignore").returncode == 9


@pytest.mark.parametrize("args", [("unknown",), ("verify", "tests/test_cli.py"), ("changes", "main", "extra")])
def test_invalid_commands_are_rejected(dev_workspace, args):
    assert _run_dev(dev_workspace, *args).returncode == 2
    assert not (dev_workspace / "calls.txt").exists()


def test_context_outlines_code_without_importing_it_or_reading_dotenv(dev_repository):
    (dev_repository / ".env").write_text("TELEGRAM_BOT_TOKEN=secret-marker\n")
    result = _run_dev(dev_repository, "context", "example.py")
    assert result.returncode == 0, result.stderr
    assert "example.py:1:def example():" in result.stdout
    assert "secret-marker" not in result.stdout and "private-value" not in result.stdout
    assert not (dev_repository / "calls.txt").exists()


@pytest.mark.parametrize("target,code", [("example.py", 0), ("empty.py", 0), ("missing.py", 1)])
def test_context_uses_standard_grep_when_ripgrep_is_unavailable(dev_repository, monkeypatch, target, code):
    binaries = dev_repository / "bin"
    binaries.mkdir()
    for name in ("bash", "dirname", "git", "grep"):
        (binaries / name).symlink_to(shutil.which(name))
    (dev_repository / "empty.py").write_text("# No imports or symbols\n")
    monkeypatch.setenv("PATH", str(binaries))
    result = _run_dev(dev_repository, "context", target)
    assert result.returncode == code, result.stderr
    if target == "example.py":
        assert "example.py:1:def example():" in result.stdout


def test_changes_includes_committed_staged_unstaged_and_untracked_names(dev_repository):
    path = dev_repository / "example.py"
    path.write_text("# committed\n")
    _git(
        dev_repository,
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qam",
        "update",
    )
    path.write_text("# staged\n")
    _git(dev_repository, "add", "example.py")
    path.write_text("# unstaged\n")
    (dev_repository / "new.py").write_text("# untracked\n")
    result = _run_dev(dev_repository, "changes")
    assert result.returncode == 0, result.stderr
    assert all(label in result.stdout for label in ("Committed since main", "update", "Staged:", "Unstaged:", "new.py"))


def test_unknown_change_base_is_reported_as_a_failure(dev_repository):
    assert _run_dev(dev_repository, "changes", "does-not-exist").returncode != 0


@pytest.mark.parametrize(
    "override",
    [
        {"GIT_DIR": "/dev/null"},
        {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.bare", "GIT_CONFIG_VALUE_0": "true"},
    ],
)
def test_temporary_git_commands_ignore_inherited_repository_and_configuration_controls(
    dev_repository, monkeypatch, override
):
    config = dev_repository / "untrusted.gitconfig"
    config.write_text("[core]\n    bare = true\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    for name, value in override.items():
        monkeypatch.setenv(name, value)
    assert _git(dev_repository, "rev-parse", "--show-toplevel").strip() == str(dev_repository)
    result = _run_dev(dev_repository, "context", "example.py")
    assert result.returncode == 0, result.stderr
    assert "example.py:1:def example():" in result.stdout
