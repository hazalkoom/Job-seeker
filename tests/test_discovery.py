from dataclasses import replace
from datetime import datetime, timedelta, timezone
import logging
import httpx
from app import discovery, storage, telegram


def _enable_delivery(monkeypatch, sent):
    monkeypatch.setattr(telegram, "configured", lambda: True)
    monkeypatch.setattr(telegram, "send_message", lambda text, **kwargs: sent.append(kwargs["url"]) or True)


def test_source_failure_does_not_suppress_other_results(job_factory):
    def broken():
        raise RuntimeError("password=must-not-appear")

    jobs, counts, errors = discovery.fetch_all([("broken", broken), ("working", lambda: [job_factory()])])
    assert len(jobs) == 1 and counts == {"broken": 0, "working": 1}
    assert errors == [{"source": "broken", "error": "RuntimeError"}]


def test_source_http_failure_reports_status_without_request_or_exception_details(caplog):
    request = httpx.Request("GET", "https://private:secret-marker@example.invalid/feed?key=secret-marker")
    response = httpx.Response(429, request=request)

    def broken():
        raise httpx.HTTPStatusError("secret-marker", request=request, response=response)

    jobs, counts, errors = discovery.fetch_all([("fixture", broken)])
    assert not jobs and counts == {"fixture": 0}
    assert errors == [{"source": "fixture", "error": "HTTPStatusError", "http_status": 429}]
    assert "source_failed source=fixture error=HTTPStatusError http_status=429" in caplog.text
    assert "secret-marker" not in caplog.text and "example.invalid" not in caplog.text


def test_source_progress_measures_worker_execution_without_logging_job_content(monkeypatch, caplog, job_factory):
    clock = iter((10.0, 10.125))
    monkeypatch.setattr(discovery, "monotonic", lambda: next(clock))
    caplog.set_level(logging.INFO, logger="app.discovery")
    discovery.fetch_all([("fixture", lambda: [job_factory(title="private-marker")])])
    assert "source_finished source=fixture elapsed_seconds=0.125" in caplog.text
    assert "source_complete source=fixture jobs=1" in caplog.text
    assert "private-marker" not in caplog.text


def test_failed_sources_still_report_execution_time(monkeypatch, caplog):
    def broken():
        raise ValueError("private-marker")

    clock = iter((20.0, 20.25))
    monkeypatch.setattr(discovery, "monotonic", lambda: next(clock))
    caplog.set_level(logging.INFO, logger="app.discovery")
    discovery.fetch_all([("fixture", broken)])
    assert "source_finished source=fixture elapsed_seconds=0.250" in caplog.text
    assert "private-marker" not in caplog.text


def test_url_and_ats_aliases_keep_the_best_description(job_factory):
    first = job_factory(url="https://boards.greenhouse.io/acme/jobs/123?utm_source=feed", description_quality="summary")
    second = job_factory(url="https://job-boards.greenhouse.io/acme/jobs/123", source="board")
    assert discovery.deduplicate_jobs([first, second]) == [second]


def test_dry_run_does_not_write_or_notify(tmp_path, monkeypatch, job_factory):
    path = tmp_path / "missing.sqlite3"
    monkeypatch.setattr(storage, "settings", replace(storage.settings, database_path=str(path)))
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([job_factory()], {"fixture": 1}, []))
    monkeypatch.setattr(
        telegram, "send_message", lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("Unexpected send"))
    )
    report = discovery.run_once(dry_run=True)
    assert report["dry_run"] and len(report["preview"]) == 1
    assert not path.exists()


def test_confirmed_delivery_is_not_repeated_after_another_run(database, monkeypatch, job_factory):
    sent = []
    _enable_delivery(monkeypatch, sent)
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([job_factory()], {"fixture": 1}, []))
    assert discovery.run_once()["telegram_messages_sent"] == 1
    assert discovery.run_once()["telegram_messages_sent"] == 0
    assert len(sent) == 1


def test_failed_delivery_stays_pending_and_is_retried(database, monkeypatch, job_factory):
    monkeypatch.setattr(telegram, "configured", lambda: True)
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([job_factory()], {"fixture": 1}, []))
    monkeypatch.setattr(telegram, "send_message", lambda *_a, **_k: False)
    assert discovery.run_once()["delivery_failures"] == 1
    assert len(storage.pending_jobs()) == 1
    sent = []
    _enable_delivery(monkeypatch, sent)
    assert discovery.run_once()["telegram_messages_sent"] == 1
    assert not storage.pending_jobs()


def test_malformed_telegram_retry_metadata_reports_failure_and_preserves_pending_history(
    database, monkeypatch, job_factory
):
    monkeypatch.setattr(telegram, "configured", lambda: True)
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([job_factory()], {"fixture": 1}, []))
    monkeypatch.setattr(telegram, "_post", lambda _payload: (429, {"parameters": ["invalid"]}))
    monkeypatch.setattr(telegram.time, "sleep", lambda _seconds: None)
    report = discovery.run_once()
    assert report["delivery_failures"] == 1 and report["telegram_messages_sent"] == 0
    assert len(storage.pending_jobs()) == 1
    with storage.connection(readonly=True) as connection:
        assert connection.execute("SELECT COUNT(*) FROM discovery_receipts").fetchone()[0] == 0


def test_alert_limit_leaves_unsent_jobs_pending(database, monkeypatch, job_factory):
    sent = []
    _enable_delivery(monkeypatch, sent)
    monkeypatch.setattr(discovery, "settings", replace(discovery.settings, max_alerts_per_run=1))
    jobs = [job_factory(source_id=str(i), url=f"https://example.org/jobs/{i}") for i in range(3)]
    monkeypatch.setattr(discovery, "fetch_all", lambda: (jobs, {"fixture": 3}, []))
    assert discovery.run_once()["telegram_messages_sent"] == 1
    assert len(storage.pending_jobs()) == 2


def test_pending_delivery_reassesses_tier_before_stale_score(database, monkeypatch, job_factory):
    stretch = job_factory(
        source_id="stretch",
        url="https://example.org/stretch",
        description="Backend Python. Requires 2-5 years experience.",
    )
    core = job_factory(source_id="core", url="https://example.org/core")
    storage.upsert_job(stretch, "match", 100, [], [])
    storage.upsert_job(core, "review", 1, [], [])
    monkeypatch.setattr(discovery, "settings", replace(discovery.settings, max_alerts_per_run=1))
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([], {"fixture": 0}, []))
    sent = []
    _enable_delivery(monkeypatch, sent)
    report = discovery.run_once()
    assert sent == [core.url]
    assert report["selected_counts"]["core"] == 1


def test_preview_and_delivery_share_selection_order(database, monkeypatch, job_factory):
    stretch = job_factory(
        source_id="stretch",
        url="https://example.org/stretch",
        description="Junior Python backend. Requires 2-5 years experience.",
    )
    core = job_factory(source_id="core", url="https://example.org/core")
    jobs = [stretch, core]
    monkeypatch.setattr(discovery, "fetch_all", lambda: (jobs, {"fixture": 2}, []))
    preview = discovery.run_once(dry_run=True)["preview"]
    sent = []
    _enable_delivery(monkeypatch, sent)
    discovery.run_once()
    assert [item["url"] for item in preview] == sent


def test_pending_job_is_requalified_before_delivery(database, monkeypatch, job_factory):
    old = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    storage.upsert_job(job_factory(posted_at=old), "match", 90, [], [])
    sent = []
    _enable_delivery(monkeypatch, sent)
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([], {"fixture": 0}, []))
    assert discovery.run_once()["telegram_messages_sent"] == 0
    assert not sent


def test_new_ats_alias_is_suppressed_by_persisted_receipt(database, monkeypatch, job_factory):
    sent = []
    _enable_delivery(monkeypatch, sent)
    job = job_factory(url="https://boards.greenhouse.io/acme/jobs/42")
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([job], {"fixture": 1}, []))
    assert discovery.run_once()["telegram_messages_sent"] == 1
    alias = replace(job, source="other", source_id="alias", url="https://job-boards.greenhouse.io/acme/jobs/42")
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([alias], {"other": 1}, []))
    assert discovery.run_once()["telegram_messages_sent"] == 0


def test_missing_telegram_configuration_stops_before_search(monkeypatch):
    import pytest

    monkeypatch.setattr(telegram, "configured", lambda: False)
    monkeypatch.setattr(discovery, "fetch_all", lambda: (_ for _ in ()).throw(AssertionError("Unexpected search")))
    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
        discovery.run_once()


def test_sparse_software_listing_is_reviewed_instead_of_discarded(job_factory):
    from app.matching import classify

    job = job_factory(
        title="Junior Software Engineer", description="Category: software-engineering", description_quality="metadata"
    )
    status, value, _, concerns = classify(job)
    assert status == "review" and value >= 60
    assert any("primary stack is unverified" in concern for concern in concerns)


def test_structured_country_exclusion_overrides_a_cairo_worksite(job_factory):
    from app.matching import classify
    from app.sources.himalayas import _eligibility_metadata

    eligibility = _eligibility_metadata(
        {"locationRestrictions": [{"alpha2": "US", "name": "United States"}], "timezoneRestrictions": []}
    )
    status, _, _, concerns = classify(job_factory(location="Cairo", remote=True, eligibility=eligibility))
    assert status == "reject" and any("exclude Egypt" in concern for concern in concerns)


def test_stale_queue_rows_cannot_hide_fresh_jobs_at_the_batch_limit(database, monkeypatch, job_factory):
    old = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    storage.upsert_job(job_factory(source_id="old", posted_at=old), "match", 100, [], [])
    fresh = job_factory(source_id="fresh", url="https://example.org/jobs/fresh")
    storage.upsert_job(fresh, "match", 80, [], [])
    pending = storage.pending_jobs
    monkeypatch.setattr(storage, "pending_jobs", lambda **kwargs: pending(**{**kwargs, "limit": 1}))
    monkeypatch.setattr(discovery, "fetch_all", lambda: ([], {"fixture": 0}, []))
    sent = []
    _enable_delivery(monkeypatch, sent)
    assert discovery.run_once()["telegram_messages_sent"] == 1
    assert sent == [fresh.url]
