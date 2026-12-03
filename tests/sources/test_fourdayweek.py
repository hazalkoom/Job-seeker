from types import SimpleNamespace
import json
import pytest
from app.matching import classify
from app.sources import fourdayweek

ITEM = {
    "id": "one",
    "title": "Junior Python Backend Developer",
    "company": {"name": "Example", "hires_worldwide": True},
    "url": "https://4dayweek.io/job/example-one",
    "description": "Python and Django. 0-1 years of experience.",
    "posted_at": "2026-12-01T12:00:00Z",
    "work_arrangement": "remote",
    "locations": [{"country": "Egypt", "city": "Cairo", "work_arrangement": "remote"}],
}


def _setup(monkeypatch, get, pages=3):
    monkeypatch.setattr(fourdayweek, "settings", SimpleNamespace(source_max_pages=pages))
    monkeypatch.setattr(fourdayweek, "get_json", get)


def test_maps_full_description_original_date_and_job_countries():
    job = fourdayweek._parse(ITEM)
    assert job.source == "fourdayweek" and job.company == "Example"
    assert job.posted_at == ITEM["posted_at"] and job.date_kind == "posted"
    assert job.description_quality == "full" and job.remote
    assert json.loads(job.eligibility.removeprefix("countries:v1:")) == ["Egypt"]


def test_company_worldwide_flag_does_not_override_job_countries(job_factory):
    job = fourdayweek._parse({**ITEM, "locations": [{"country": "Latvia"}]})
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "reject"


def test_missing_country_fields_do_not_become_worldwide(job_factory):
    job = fourdayweek._parse({**ITEM, "locations": []})
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "review"


def test_missing_publication_is_not_replaced_by_insertion_date():
    job = fourdayweek._parse({**ITEM, "posted_at": None, "inserted": "2026-12-03T12:00:00Z"})
    assert job.posted_at == "" and job.date_kind == "unknown"


@pytest.mark.parametrize("cap,expected", [(1, [1]), (3, [1, 2])])
def test_pagination_obeys_cap_and_has_more(monkeypatch, cap, expected):
    calls = []

    def get(_url, *, params):
        page = params["page"]
        calls.append(page)
        return {"data": [{**ITEM, "id": str(page)}], "has_more": page < 2}

    _setup(monkeypatch, get, cap)
    assert len(fourdayweek._read_query("Egypt")) == len(expected)
    assert calls == expected


def test_repeated_pages_stop_even_when_provider_claims_more(monkeypatch):
    calls = []

    def get(_url, *, params):
        calls.append(params["page"])
        return {"data": [ITEM], "has_more": True}

    _setup(monkeypatch, get, 5)
    assert len(fourdayweek._read_query("Egypt")) == 1
    assert calls == [1, 2]


def test_query_budget_and_cross_query_deduplication(monkeypatch):
    calls = []

    def get(_url, *, params):
        calls.append(params)
        return {"data": [ITEM], "has_more": False}

    _setup(monkeypatch, get)
    assert len(fourdayweek.fetch_jobs()) == 1 and len(calls) == 2
    assert calls[0]["country"] == "Egypt" and "country" not in calls[1]


def test_one_query_failure_does_not_hide_other_query(monkeypatch):
    def get(_url, *, params):
        if params.get("country"):
            raise ValueError("temporary failure")
        return {"data": [ITEM], "has_more": False}

    _setup(monkeypatch, get)
    assert len(fourdayweek.fetch_jobs()) == 1


@pytest.mark.parametrize("data", [{}, [], {"data": None}])
def test_total_or_malformed_provider_failure_is_visible(monkeypatch, data):
    _setup(monkeypatch, lambda *_a, **_k: data)
    with pytest.raises(RuntimeError, match="All 4dayweek queries failed"):
        fourdayweek.fetch_jobs()


def test_valid_empty_provider_is_successful(monkeypatch):
    _setup(monkeypatch, lambda *_a, **_k: {"data": [], "has_more": False})
    assert fourdayweek.fetch_jobs() == []


def test_later_page_failure_keeps_earlier_results_and_warns(monkeypatch, caplog):
    def get(_url, *, params):
        if "country" not in params:
            return {"data": [], "has_more": False}
        if params["page"] == 2:
            raise ValueError("private provider details")
        return {"data": [ITEM], "has_more": True}

    _setup(monkeypatch, get)
    jobs = fourdayweek.fetch_jobs()
    assert len(jobs) == 1 and jobs[0].source_id == "one"
    assert "partial query" in caplog.text and "private provider details" not in caplog.text
