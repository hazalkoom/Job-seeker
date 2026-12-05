import json
import logging
import os
import sqlite3
import subprocess
import sys
from uuid import UUID
import pytest
from app import cli

CORRELATED_RUN = """from app import cli
import logging

def fake_run(**kwargs):
    logging.getLogger("httpx").info("http-secret-marker")
    return {"source_counts": {"fixture": 0}, "source_errors": [], "delivery_failures": 0}

cli.run_once = fake_run
raise SystemExit(cli.main(["--verbose", "run", "--dry-run"]))
"""


def test_cli_sources_does_not_fetch_jobs(monkeypatch, capsys):
    monkeypatch.setattr(cli, "enabled_sources", lambda: [("fixture", None)])
    assert cli.main(["sources"]) == 0
    assert json.loads(capsys.readouterr().out) == ["fixture"]


def test_cli_dry_run_dispatches_explicit_preview(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(
        cli,
        "run_once",
        lambda **kwargs: calls.append(kwargs)
        or {"source_counts": {"fixture": 0}, "source_errors": [], "delivery_failures": 0},
    )
    assert cli.main(["run", "--dry-run"]) == 0
    assert calls == [{"dry_run": True}]


@pytest.mark.parametrize(
    "report",
    [
        {"source_counts": {"fixture": 0}, "source_errors": [{"source": "fixture"}], "delivery_failures": 0},
        {"source_counts": {"fixture": 1}, "source_errors": [], "delivery_failures": 1},
    ],
)
def test_cli_failures_return_nonzero(monkeypatch, report, capsys):
    monkeypatch.setattr(cli, "run_once", lambda **_kwargs: report)
    assert cli.main(["run"]) == 1


def test_cli_rejects_removed_submission_commands():
    with pytest.raises(SystemExit):
        cli.main(["run", "--mode", "submit-one"])


def test_configuration_errors_explain_the_missing_setting(monkeypatch, caplog):
    def missing(**_kwargs):
        raise ValueError("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")

    monkeypatch.setattr(cli, "run_once", missing)
    assert cli.main(["run"]) == 2
    assert "TELEGRAM_BOT_TOKEN" in caplog.text


def test_run_report_has_a_correlation_id_and_monotonic_duration(monkeypatch, capsys):
    report = {"source_counts": {"fixture": 0}, "source_errors": [], "delivery_failures": 0}
    monkeypatch.setattr(cli, "run_once", lambda **_kwargs: report)
    clock = iter((10.0, 10.25))
    monkeypatch.setattr(cli, "monotonic", lambda: next(clock))
    assert cli.main(["run", "--dry-run"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert UUID(output["run_id"]).hex == output["run_id"]
    assert output["elapsed_seconds"] == 0.25


@pytest.mark.parametrize("error_type", [ValueError, OSError, sqlite3.OperationalError])
def test_command_errors_do_not_expose_exception_details(monkeypatch, caplog, error_type):
    def broken(**_kwargs):
        raise error_type("secret-marker https://example.invalid/?token=secret-marker")

    monkeypatch.setattr(cli, "run_once", broken)
    assert cli.main(["run"]) == 2
    assert error_type.__name__ in caplog.text
    assert "secret-marker" not in caplog.text and "example.invalid" not in caplog.text


def test_verbose_mode_enables_application_progress_without_http_library_logs(monkeypatch, caplog):
    for name in ("app", "httpx", "httpcore"):
        caplog.set_level(logging.WARNING, logger=name)
    monkeypatch.setattr(cli, "enabled_sources", lambda: [])
    assert cli.main(["--verbose", "sources"]) == 0
    assert logging.getLogger("app").getEffectiveLevel() == logging.INFO
    assert logging.getLogger("httpx").getEffectiveLevel() == logging.WARNING
    assert logging.getLogger("httpcore").getEffectiveLevel() == logging.WARNING


def test_standalone_cli_correlates_json_and_stderr_without_enabling_http_logs():
    result = subprocess.run(
        [sys.executable, "-c", CORRELATED_RUN],
        env={**os.environ, "JOBHUNTER_ENV_FILE": "/dev/null"},
        text=True,
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert f"run_id={report['run_id']}" in result.stderr
    assert "run_started" in result.stderr and "run_complete" in result.stderr
    assert "http-secret-marker" not in result.stderr


@pytest.mark.parametrize(
    "state,code", [("ready", 0), ("missing", 0), ("needs_migration", 0), ("incompatible", 2), ("error", 2)]
)
def test_doctor_reports_local_health_with_actionable_exit_codes(monkeypatch, capsys, state, code):
    monkeypatch.setattr(cli, "collect_diagnostics", lambda: {"database": {"state": state}})
    monkeypatch.setattr(cli, "run_once", lambda **_kwargs: pytest.fail("Unexpected search"))
    assert cli.main(["doctor"]) == code
    assert json.loads(capsys.readouterr().out) == {"database": {"state": state}}
