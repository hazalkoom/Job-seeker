from types import SimpleNamespace
import pytest
from app.sources import pinpoint

ITEM = {
    "id": "posting-7",
    "job": {"id": "42"},
    "title": "Junior Python Backend Developer",
    "url": "https://example.pinpointhq.com/en/postings/a-uuid",
    "workplace_type": "hybrid",
    "location": {"city": "New Cairo", "province": "Egypt", "name": "Example HQ"},
    "description": "<p>Python</p>",
    "key_responsibilities": "Build APIs",
    "skills_knowledge_expertise": "Django required",
    "benefits": "Paid leave",
    "deadline_at": "2026-12-31",
    "employment_type_text": "Full Time",
}
RSS = """<rss><channel><item><title>Different translated title</title>
<link>https://careers.example.com/jobs/42</link><guid>https://example.pinpointhq.com/jobs/42</guid>
<pubDate>Tue, 01 Dec 2026 08:00:00 +0000</pubDate></item></channel></rss>"""


def _setup(monkeypatch, get_json, get_text):
    monkeypatch.setattr(pinpoint, "settings", SimpleNamespace(pinpoint_boards=(("Example", "example"),)))
    monkeypatch.setattr(pinpoint, "get_json", get_json)
    monkeypatch.setattr(pinpoint, "get_text", get_text)


def test_joins_dates_by_job_id_across_custom_hosts_and_posting_ids(monkeypatch):
    _setup(monkeypatch, lambda _url: {"data": [ITEM]}, lambda _url: RSS)
    job = pinpoint.fetch_jobs()[0]
    assert job.source_id == "posting-7" and job.url == ITEM["url"]
    assert job.posted_at == "2026-12-01T08:00:00+00:00" and job.date_kind == "posted"
    assert job.location == "New Cairo, Egypt, Example HQ" and job.workplace_type == "hybrid"
    assert not job.remote and job.description_quality == "full"
    assert all(part in job.description for part in ("Python", "Build APIs", "Django required", "Paid leave"))


def test_title_or_deadline_is_never_a_publication_date_fallback(monkeypatch):
    _setup(monkeypatch, lambda _url: {"data": [ITEM]}, lambda _url: RSS.replace("/jobs/42", "/jobs/99"))
    job = pinpoint.fetch_jobs()[0]
    assert job.posted_at == "" and job.date_kind == "unknown"


def test_one_json_and_one_rss_request_per_board(monkeypatch):
    calls = []

    def json_get(url):
        calls.append(url)
        return {"data": [ITEM]}

    def text_get(url):
        calls.append(url)
        return RSS

    _setup(monkeypatch, json_get, text_get)
    assert len(pinpoint.fetch_jobs()) == 1
    assert calls == ["https://example.pinpointhq.com/postings.json", "https://example.pinpointhq.com/jobs.rss"]


def test_missing_json_job_identity_cannot_borrow_a_date(monkeypatch):
    _setup(monkeypatch, lambda _url: {"data": [{**ITEM, "job": None}]}, lambda _url: RSS)
    assert pinpoint.fetch_jobs()[0].posted_at == ""


def test_partial_tenant_failure_preserves_other_tenant(monkeypatch):
    def get(url):
        if "broken" in url:
            raise ValueError("Invalid feed")
        return {"data": [ITEM]}

    _setup(monkeypatch, get, lambda _url: RSS)
    monkeypatch.setattr(
        pinpoint, "settings", SimpleNamespace(pinpoint_boards=(("Broken", "broken"), ("Example", "example")))
    )
    assert len(pinpoint.fetch_jobs()) == 1


@pytest.mark.parametrize("data", [{}, [], {"data": None}])
def test_malformed_or_total_failure_is_visible(monkeypatch, data):
    _setup(monkeypatch, lambda _url: data, lambda _url: RSS)
    with pytest.raises(RuntimeError, match="All configured boards failed"):
        pinpoint.fetch_jobs()


def test_empty_metadata_board_is_valid(monkeypatch):
    _setup(monkeypatch, lambda _url: {"data": []}, lambda _url: "<rss><channel/></rss>")
    assert pinpoint.fetch_jobs() == []
