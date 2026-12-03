from datetime import datetime, timezone
from types import SimpleNamespace
from app.sources import google_jobs


def test_google_rotation_obeys_the_query_budget(monkeypatch):
    config = SimpleNamespace(
        google_jobs_fixed_query="Egypt",
        google_jobs_rotating_queries=("Python remote", "Node remote", "Angular Egypt"),
        google_jobs_queries_per_run=2,
    )
    monkeypatch.setattr(google_jobs, "settings", config)
    queries = google_jobs._query_terms(now=datetime(2026, 12, 3, 0, tzinfo=timezone.utc))
    assert queries[0] == "Egypt" and len(queries) == 2


def test_google_iso_dates_remain_verified():
    assert google_jobs._relative_posted_at("2026-12-03T08:00:00Z") == "2026-12-03T08:00:00+00:00"


def test_google_prefers_employer_link_over_aggregator():
    item = {
        "apply_options": [
            {"title": "Aggregator", "link": "https://board.example/job"},
            {"title": "Company website", "link": "https://employer.example/job"},
        ]
    }
    assert google_jobs._application_url(item) == "https://employer.example/job"
