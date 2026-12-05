from dataclasses import replace
import sqlite3
from app import storage


def test_legacy_database_migrates_without_losing_rows_or_history(tmp_path, monkeypatch):
    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE jobs(id INTEGER PRIMARY KEY, source TEXT, source_id TEXT, title TEXT, company TEXT, location TEXT, url TEXT, created_at TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO jobs VALUES(1,'fixture','1','Role','Employer','Cairo','https://example.org/one','2026-12-01')"
        )
        db.execute("CREATE TABLE legacy_history(note TEXT)")
        db.execute("INSERT INTO legacy_history VALUES('preserve')")
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    storage.init_db()
    assert storage.list_jobs()[0]["first_seen_at"] == "2026-12-01"
    with storage.connection(readonly=True) as db:
        assert db.execute("SELECT note FROM legacy_history").fetchone()[0] == "preserve"


def test_legacy_required_created_at_is_filled_for_new_jobs(database, job_factory):
    with storage.connection() as db:
        db.execute("ALTER TABLE jobs ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
    row_id, new = storage.upsert_job(job_factory(), "match", 90, [], [])
    assert new and row_id
    with storage.connection(readonly=True) as db:
        assert db.execute("SELECT created_at FROM jobs WHERE id=?", (row_id,)).fetchone()[0]


def test_legacy_notifications_seed_delivery_receipts(database, job_factory):
    job = job_factory()
    row_id, _ = storage.upsert_job(job, "match", 90, [], [])
    with storage.connection() as db:
        db.execute("UPDATE jobs SET notified_at='2026-12-01' WHERE id=?", (row_id,))
    storage.init_db()
    with storage.connection(readonly=True) as db:
        assert db.execute("SELECT identity FROM discovery_receipts").fetchone()[0] == storage.identity(job.url)


def test_reading_missing_database_creates_nothing(tmp_path, monkeypatch):
    path = tmp_path / "missing.sqlite3"
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    assert storage.list_jobs() == []
    assert not path.exists()


def test_new_rejections_do_not_bloat_discovery_history(database, job_factory):
    assert storage.upsert_job(job_factory(), "reject", 0, [], ["Unsuitable"])[1] is False
    assert storage.list_jobs() == []


def test_delivered_aliases_do_not_consume_the_pending_limit(database, job_factory):
    job = job_factory(url="https://boards.greenhouse.io/acme/jobs/42")
    row_id, _ = storage.upsert_job(job, "match", 100, [], [])
    storage.mark_notified(row_id, job.url)
    alias = replace(job, source="other", source_id="alias", url="https://job-boards.greenhouse.io/acme/jobs/42")
    storage.upsert_job(alias, "match", 100, [], [])
    fresh = job_factory(source_id="fresh", url="https://example.org/jobs/fresh")
    fresh_id, _ = storage.upsert_job(fresh, "match", 80, [], [])
    assert [row["id"] for row in storage.pending_jobs(limit=1)] == [fresh_id]


def test_ranked_pending_prefers_better_alias_and_ignores_stored_score(database, job_factory):
    first = job_factory(url="https://boards.greenhouse.io/acme/jobs/42")
    better = replace(first, source="later", url="https://job-boards.greenhouse.io/acme/jobs/42")
    storage.upsert_job(first, "match", 100, [], [])
    better_id, _ = storage.upsert_job(better, "review", 1, [], [])
    rank = lambda row: (0 if row["source"] == "later" else 1,)
    rows = storage.pending_jobs(limit=1, rank=rank)
    assert [row["id"] for row in rows] == [better_id]
