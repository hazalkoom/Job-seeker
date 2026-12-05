"""Read-only local health checks never fetch, migrate or expose private values."""

from dataclasses import replace
from importlib.metadata import PackageNotFoundError
import json
import sqlite3
from types import SimpleNamespace
import pytest
from app import diagnostics, sources, storage


def test_diagnostics_only_expose_presence_and_public_configuration(database, monkeypatch):
    private = replace(
        diagnostics.settings,
        telegram_bot_token="secret-marker",
        telegram_chat_id="private-chat",
        serpapi_api_key="api-secret-marker",
        greenhouse_boards=(("Employer", "board-secret-marker"),),
    )
    monkeypatch.setattr(diagnostics, "settings", private)
    monkeypatch.setattr(sources, "settings", private)
    monkeypatch.setattr(sources, "import_module", lambda *_args: pytest.fail("Unexpected adapter import"))
    monkeypatch.setattr(storage, "init_db", lambda: pytest.fail("Unexpected migration"))
    report = diagnostics.collect_diagnostics()
    assert report["telegram"] == {"bot_token_present": True, "chat_id_present": True}
    assert "max_stretch_alerts_per_run" in report["budgets"]
    assert report["database"]["state"] == "ready"
    encoded = json.dumps(report)
    assert "secret-marker" not in encoded and "private-chat" not in encoded
    assert str(database) not in encoded and "https://" not in encoded


def test_missing_distribution_metadata_does_not_prevent_other_diagnostics(database, monkeypatch):
    def missing_metadata(name):
        raise PackageNotFoundError(name)

    monkeypatch.setattr(diagnostics, "version", missing_metadata)
    report = diagnostics.collect_diagnostics()
    assert set(report["dependencies"].values()) == {"unknown"}
    assert report["database"]["state"] == "ready"


def test_missing_history_is_not_created_and_parent_directory_stays_absent(tmp_path, monkeypatch):
    path = tmp_path / "missing-parent" / "history.sqlite3"
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    assert storage.inspect_history() == {"state": "missing"}
    assert not path.parent.exists()


def test_history_diagnostics_count_rows_without_writing_or_returning_job_details(database, job_factory):
    storage.upsert_job(job_factory(title="private-marker"), "match", 90, [], [])
    second = job_factory(source_id="two", url="https://example.invalid/two")
    row_id, _ = storage.upsert_job(second, "review", 65, [], [])
    storage.mark_notified(row_id, second.url)
    before = database.read_bytes()
    report = storage.inspect_history()
    assert report == {
        "state": "ready",
        "jobs": 2,
        "by_status": {"match": 1, "review": 1},
        "pending_rows": 1,
        "delivery_receipts": 1,
    }
    assert "private-marker" not in json.dumps(report) and "https://" not in json.dumps(report)
    assert database.read_bytes() == before


def test_legacy_history_is_identified_without_migration(tmp_path, monkeypatch):
    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as database:
        database.execute("CREATE TABLE jobs(id INTEGER PRIMARY KEY, title TEXT, url TEXT)")
        database.execute("INSERT INTO jobs VALUES(1,'private-marker','https://example.invalid/one')")
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    before = path.read_bytes()
    assert storage.inspect_history() == {"state": "needs_migration"}
    assert path.read_bytes() == before


@pytest.mark.parametrize("schema", ["CREATE TABLE unrelated(value TEXT)", "CREATE TABLE jobs(value TEXT)"])
def test_unrelated_or_incompatible_history_is_identified_without_changes(tmp_path, monkeypatch, schema):
    path = tmp_path / "unrelated.sqlite3"
    with sqlite3.connect(path) as database:
        database.execute(schema)
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    before = path.read_bytes()
    assert storage.inspect_history() == {"state": "incompatible"}
    assert path.read_bytes() == before


def test_corrupt_history_is_reported_without_exposing_contents(tmp_path, monkeypatch):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"private-marker not a database")
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    assert storage.inspect_history() == {"state": "error", "error": "DatabaseError"}
    assert path.read_bytes() == b"private-marker not a database"


def test_incompatible_receipt_schema_is_detected(database):
    with storage.connection() as connection:
        connection.execute("DROP TABLE discovery_receipts")
        connection.execute("CREATE TABLE discovery_receipts(value TEXT)")
    assert storage.inspect_history() == {"state": "incompatible"}


def test_unknown_status_text_is_grouped_without_returning_it(database, job_factory):
    storage.upsert_job(job_factory(), "private-marker", 0, [], [])
    report = storage.inspect_history()
    assert report["by_status"] == {"other": 1}
    assert "private-marker" not in json.dumps(report)


def test_history_diagnostic_connection_rejects_writes(database, monkeypatch):
    def try_write(connection):
        connection.execute("DELETE FROM jobs")

    before = database.read_bytes()
    monkeypatch.setattr(storage, "_history_counts", try_write)
    assert storage.inspect_history() == {"state": "error", "error": "OperationalError"}
    assert database.read_bytes() == before


def test_sqlite_diagnostics_stop_when_the_progress_budget_is_exhausted(database, monkeypatch):
    with storage.connection() as connection:
        connection.executemany(
            "INSERT INTO jobs(source,source_id,title,url) VALUES('fixture',?,'Role','https://example.invalid')",
            [(str(index),) for index in range(2000)],
        )
    clock = iter((0.0, 3.0))
    monkeypatch.setattr(storage, "monotonic", lambda: next(clock, 3.0))
    assert storage.inspect_history() == {"state": "error", "error": "OperationalError"}


@pytest.mark.parametrize(
    "enabled,boards,state",
    [(False, (), "disabled"), (True, (), "unconfigured"), (True, (("Fixture", "private-marker"),), "ready")],
)
def test_source_activation_uses_the_reported_readiness_state(monkeypatch, enabled, boards, state):
    monkeypatch.setattr(sources, "PROVIDERS", (("greenhouse", "greenhouse_boards"),))
    monkeypatch.setattr(
        sources, "settings", replace(sources.settings, enable_greenhouse=enabled, greenhouse_boards=boards)
    )
    imported = []
    adapter = SimpleNamespace(fetch_jobs=lambda: [])
    monkeypatch.setattr(sources, "import_module", lambda name: imported.append(name) or adapter)
    assert sources.source_states() == [{"name": "greenhouse", "state": state, "prerequisite": "GREENHOUSE_BOARDS"}]
    assert sources.enabled_sources() == ([("greenhouse", adapter.fetch_jobs)] if state == "ready" else [])
    assert imported == (["app.sources.greenhouse"] if state == "ready" else [])
