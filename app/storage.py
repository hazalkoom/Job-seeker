"""SQLite discovery history and delivery receipts; legacy tables stay untouched."""

from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from time import monotonic
from typing import Any, Callable
from app.config import settings
from app.models import Job
from app.urls import ats_posting_key, canonical_job_url

COLUMNS = {
    "source": "TEXT NOT NULL DEFAULT ''",
    "source_id": "TEXT NOT NULL DEFAULT ''",
    "title": "TEXT NOT NULL DEFAULT ''",
    "company": "TEXT NOT NULL DEFAULT ''",
    "location": "TEXT NOT NULL DEFAULT ''",
    "url": "TEXT NOT NULL DEFAULT ''",
    "description": "TEXT NOT NULL DEFAULT ''",
    "posted_at": "TEXT NOT NULL DEFAULT ''",
    "date_kind": "TEXT NOT NULL DEFAULT 'unknown'",
    "remote": "INTEGER NOT NULL DEFAULT 0",
    "workplace_type": "TEXT NOT NULL DEFAULT 'unknown'",
    "employment_type": "TEXT NOT NULL DEFAULT ''",
    "eligibility": "TEXT NOT NULL DEFAULT ''",
    "description_quality": "TEXT NOT NULL DEFAULT 'unknown'",
    "status": "TEXT NOT NULL DEFAULT 'review'",
    "score": "INTEGER NOT NULL DEFAULT 0",
    "reasons": "TEXT NOT NULL DEFAULT '[]'",
    "concerns": "TEXT NOT NULL DEFAULT '[]'",
    "first_seen_at": "TEXT NOT NULL DEFAULT ''",
    "last_seen_at": "TEXT NOT NULL DEFAULT ''",
    "notified_at": "TEXT",
}


def identity(url):
    return ats_posting_key(url) or canonical_job_url(url)


def _now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connection(*, readonly=False):
    path = Path(settings.database_path).expanduser().resolve()
    if not readonly:
        path.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) if readonly else sqlite3.connect(path, timeout=20)
    database.row_factory = sqlite3.Row
    try:
        with database:
            yield database
    finally:
        database.close()


def _columns(database):
    return {row[1] for row in database.execute("PRAGMA table_info(jobs)")}


def _migrate(database):
    existing = _columns(database)
    for name, definition in COLUMNS.items():
        if name not in existing:
            database.execute(f"ALTER TABLE jobs ADD COLUMN {name} {definition}")
    if "created_at" in existing:
        database.execute("UPDATE jobs SET first_seen_at=created_at WHERE first_seen_at=''")
        database.execute("UPDATE jobs SET last_seen_at=created_at WHERE last_seen_at=''")


def init_db():
    definitions = ", ".join(f"{name} {definition}" for name, definition in COLUMNS.items())
    with connection() as database:
        if database.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Job history integrity check failed")
        database.execute(
            f"CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, {definitions}, UNIQUE(source,source_id))"
        )
        _migrate(database)
        database.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
        database.execute(
            "CREATE TABLE IF NOT EXISTS discovery_receipts (identity TEXT PRIMARY KEY, delivered_at TEXT NOT NULL)"
        )
        database.executemany(
            "INSERT OR IGNORE INTO discovery_receipts VALUES (?,?)",
            [
                (identity(row[0]), row[1])
                for row in database.execute("SELECT url,notified_at FROM jobs WHERE notified_at IS NOT NULL")
            ],
        )


def _payload(job, status, score, reasons, concerns):
    return {
        **asdict(job),
        "remote": int(job.remote),
        "status": status,
        "score": score,
        "reasons": json.dumps(reasons, ensure_ascii=False),
        "concerns": json.dumps(concerns, ensure_ascii=False),
        "last_seen_at": _now(),
    }


def _insert(database, payload):
    payload = {**payload, "first_seen_at": _now()}
    if "created_at" in _columns(database):
        payload["created_at"] = payload["first_seen_at"]
    columns = ",".join(payload)
    placeholders = ",".join("?" for _ in payload)
    return database.execute(f"INSERT INTO jobs ({columns}) VALUES ({placeholders})", tuple(payload.values())).lastrowid


def _update(database, row_id, payload):
    changes = {key: value for key, value in payload.items() if key not in {"source", "source_id"}}
    statement = ",".join(f"{key}=?" for key in changes)
    database.execute(f"UPDATE jobs SET {statement} WHERE id=?", (*changes.values(), row_id))


def upsert_job(job, status, score, reasons, concerns):
    payload = _payload(job, status, score, reasons, concerns)
    with connection() as database:
        row = database.execute(
            "SELECT id FROM jobs WHERE (source=? AND source_id=?) OR url=? LIMIT 1",
            (job.source, job.source_id, job.url),
        ).fetchone()
        if row:
            _update(database, row[0], payload)
            return row[0], False
        if status == "reject":
            return None, False
        return _insert(database, payload), True


def mark_notified(row_id, url):
    now = _now()
    with connection() as database:
        database.execute("INSERT OR REPLACE INTO discovery_receipts VALUES (?,?)", (identity(url), now))
        database.execute("UPDATE jobs SET notified_at=? WHERE id=?", (now, row_id))


def _pending_rows(database):
    return database.execute(
        "SELECT * FROM jobs WHERE status IN ('match','review') AND notified_at IS NULL ORDER BY score DESC,last_seen_at DESC"
    )


def _ranked_pending(database, limit, eligible, rank):
    receipts = {row[0] for row in database.execute("SELECT identity FROM discovery_receipts")}
    candidates = []
    for row in _pending_rows(database):
        item, key = dict(row), identity(row["url"])
        if key in receipts or eligible is not None and not eligible(item):
            continue
        priority = rank(item)
        if priority is not None:
            _retain_ranked(candidates, item, key, priority, limit)
    return [row for _priority, row in candidates]


def _retain_ranked(candidates, item, key, priority, limit):
    for index, (old_priority, old_row) in enumerate(candidates):
        if identity(old_row["url"]) == key:
            if old_priority <= priority:
                return
            candidates.pop(index)
            break
    candidates.append((priority, item))
    candidates.sort(key=lambda pair: pair[0])
    del candidates[limit:]


def pending_jobs(
    limit: int = 1000,
    *,
    eligible=None,
    rank: Callable[[dict[str, Any]], tuple | None] | None = None,
) -> list[dict[str, Any]]:
    if limit <= 0:
        return []
    with connection(readonly=True) as database:
        if rank is not None:
            return _ranked_pending(database, limit, eligible, rank)
        return _limited_pending(database, limit, eligible)


def _limited_pending(database, limit, eligible):
    seen = {row[0] for row in database.execute("SELECT identity FROM discovery_receipts")}
    candidates = []
    for row in _pending_rows(database):
        key = identity(row["url"])
        if key in seen or (eligible is not None and not eligible(row)):
            continue
        seen.add(key)
        candidates.append(dict(row))
        if len(candidates) >= limit:
            break
    return candidates


def row_job(row):
    names = Job.__dataclass_fields__
    return Job(**{key: row[key] for key in names})


def list_jobs(status=None, limit=20):
    if not Path(settings.database_path).expanduser().is_file():
        return []
    with connection(readonly=True) as database:
        where, values = (" WHERE status=?", (status, limit)) if status else ("", (limit,))
        return [
            dict(row)
            for row in database.execute("SELECT * FROM jobs" + where + " ORDER BY last_seen_at DESC LIMIT ?", values)
        ]


def _history_schema(database):
    tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    columns = _columns(database)
    if "jobs" not in tables or not {"id", "title", "url"} <= columns:
        return "incompatible"
    receipt_columns = {row[1] for row in database.execute("PRAGMA table_info(discovery_receipts)")}
    if receipt_columns and not {"identity", "delivered_at"} <= receipt_columns:
        return "incompatible"
    if not set(COLUMNS) <= columns or "discovery_receipts" not in tables:
        return "needs_migration"
    return "ready"


def _history_counts(database):
    by_status = dict(
        database.execute(
            "SELECT CASE WHEN status IN ('match','review','reject') THEN status ELSE 'other' END,COUNT(*) FROM jobs GROUP BY 1"
        )
    )
    pending = database.execute(
        "SELECT COUNT(*) FROM jobs WHERE status IN ('match','review') AND notified_at IS NULL"
    ).fetchone()[0]
    return {
        "jobs": sum(by_status.values()),
        "by_status": by_status,
        "pending_rows": pending,
        "delivery_receipts": database.execute("SELECT COUNT(*) FROM discovery_receipts").fetchone()[0],
    }


def _history_health(database):
    deadline = monotonic() + 2
    database.set_progress_handler(lambda: monotonic() >= deadline, 10_000)
    database.execute("PRAGMA busy_timeout=1000")
    if database.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
        return {"state": "error", "error": "integrity_check_failed"}
    state = _history_schema(database)
    return {"state": state, **_history_counts(database)} if state == "ready" else {"state": state}


def inspect_history() -> dict[str, object]:
    """Inspect local state without creating, migrating or repairing history."""
    try:
        Path(settings.database_path).expanduser().stat()
        with connection(readonly=True) as database:
            return _history_health(database)
    except FileNotFoundError:
        return {"state": "missing"}
    except (OSError, ValueError, sqlite3.Error) as exc:
        return {"state": "error", "error": type(exc).__name__}
