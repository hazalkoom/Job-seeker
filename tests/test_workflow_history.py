import runpy
import sqlite3
import pytest

validate = runpy.run_path(".github/scripts/validate_history.py")["validate"]


def test_valid_discovery_history_is_accepted_without_changes(database):
    before = database.read_bytes()
    validate(database)
    assert database.read_bytes() == before


def test_missing_history_is_not_created(tmp_path):
    path = tmp_path / "missing.sqlite3"
    with pytest.raises(sqlite3.OperationalError):
        validate(path)
    assert not path.exists()


def test_corrupt_history_is_rejected(tmp_path):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"not a SQLite database")
    with pytest.raises(sqlite3.DatabaseError):
        validate(path)


def test_unrelated_sqlite_database_is_not_used_as_discovery_history(tmp_path):
    path = tmp_path / "other.sqlite3"
    with sqlite3.connect(path) as database:
        database.execute("CREATE TABLE unrelated(value TEXT)")
    with pytest.raises(ValueError, match="required tables"):
        validate(path)
