import json
import pytest
from app import cli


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
