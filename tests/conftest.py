"""Offline tests must never load local secrets or call real services."""

import os

os.environ["JOBHUNTER_ENV_FILE"] = "/dev/null"

from dataclasses import replace
from datetime import datetime, timezone
import httpx
import pytest
from app import storage
from app.models import Job


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Live HTTP is prohibited in tests")

    monkeypatch.setattr(httpx, "get", blocked)
    monkeypatch.setattr(httpx, "post", blocked)
    monkeypatch.delenv("ALLOW_UNSPECIFIED_REMOTE", raising=False)


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(tmp_path / "jobs.sqlite3")))
    storage.init_db()
    return tmp_path / "jobs.sqlite3"


def _make_job(**overrides):
    values = dict(
        source="fixture",
        source_id="one",
        title="Junior Python Backend Developer",
        company="Example",
        location="Cairo, Egypt",
        url="https://example.org/jobs/one",
        description="Junior Python and Django backend development. 0-1 years of professional experience.",
        posted_at=datetime.now(timezone.utc).isoformat(),
        date_kind="posted",
        remote=False,
        workplace_type="onsite",
        employment_type="Full-time",
        eligibility="Egypt",
        description_quality="full",
    )
    return Job(**{**values, **overrides})


@pytest.fixture
def job_factory():
    return _make_job
