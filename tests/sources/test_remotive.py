from app.sources import remotive
import pytest

ITEM = {
    "id": 42,
    "title": "Junior Python Developer",
    "company_name": "Example",
    "candidate_required_location": "Egypt",
    "url": "https://remotive.com/remote-jobs/software-dev/example-42",
    "description": "Python and Django. 0-1 years of experience.",
    "publication_date": "2026-12-01T10:00:00Z",
    "job_type": "full_time",
}


def test_catalogue_uses_one_request_and_preserves_evidence(monkeypatch):
    calls = []

    def get(url):
        calls.append(url)
        return {"jobs": [ITEM, None, {"title": "Malformed"}]}

    monkeypatch.setattr(remotive, "get_json", get)
    jobs = remotive.fetch_jobs()
    assert calls == [remotive.URL] and len(jobs) == 1
    job = jobs[0]
    assert job.eligibility == "Egypt" and job.remote
    assert job.description_quality == "full" and job.date_kind == "posted"
    assert job.posted_at == ITEM["publication_date"] and job.url == ITEM["url"]


@pytest.mark.parametrize("data", [[], {}, {"jobs": None}, {"jobs": {}}])
def test_malformed_catalogue_is_not_a_successful_empty_search(monkeypatch, data):
    monkeypatch.setattr(remotive, "get_json", lambda _url: data)
    with pytest.raises(ValueError, match="jobs list"):
        remotive.fetch_jobs()


def test_valid_empty_catalogue_is_successful(monkeypatch):
    monkeypatch.setattr(remotive, "get_json", lambda _url: {"jobs": []})
    assert remotive.fetch_jobs() == []
