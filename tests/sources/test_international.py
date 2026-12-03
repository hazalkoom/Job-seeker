from types import SimpleNamespace
import pytest
from app.sources import european_tech_opportunities as eto, nomado24

ETO_ITEM = {
    "linkedinJobId": "101",
    "title": "Junior Backend Developer",
    "company": "Example",
    "location": "Berlin, Germany",
    "link": "https://example.org/jobs/101",
    "firstSeenAt": "2026-10-12T08:00:00Z",
    "employmentType": "Full-time",
    "category": "software-engineering",
    "industries": "Software",
    "startDate": "2027-01-01",
}
NOMADO_ITEM = {
    "slug": "junior-python",
    "title": "Junior Python Developer",
    "companyName": "Example",
    "location": "Germany",
    "url": "https://example.org/jobs/python",
    "publishedAt": "2026-10-12T08:00:00Z",
    "workArrangement": "remote",
    "tags": ["Python", "Django", "Anywhere"],
    "source": "Employer",
}


def _eto(monkeypatch, get_json, pages=3):
    monkeypatch.setattr(
        eto, "settings", SimpleNamespace(max_posting_age_days=7, european_tech_opportunities_max_pages=pages)
    )
    monkeypatch.setattr(eto, "get_json", get_json)


def _nomado(monkeypatch, get_json, pages=2):
    config = SimpleNamespace(
        nomado24_language="en", nomado24_max_pages=pages, nomado24_search_terms=("junior", "graduate")
    )
    monkeypatch.setattr(nomado24, "settings", config)
    monkeypatch.setattr(nomado24, "get_json", get_json)


def test_european_metadata_keeps_unverified_date_and_source_fields(monkeypatch):
    _eto(monkeypatch, lambda *_a, **_k: {"data": [ETO_ITEM]})
    jobs = eto.fetch_jobs()
    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "european_tech_opportunities" and job.source_id == "101"
    assert job.title == "Junior Backend Developer" and job.company == "Example"
    assert job.url == ETO_ITEM["link"] and job.posted_at == ETO_ITEM["firstSeenAt"]
    assert job.date_kind == "unknown" and job.description_quality == "metadata"
    assert "Software" in job.description and "2027-01-01" in job.description


def test_european_category_failure_does_not_hide_other_results(monkeypatch):
    def get(_url, *, params):
        if params["category"] == "software-engineering":
            raise RuntimeError("temporary outage")
        return {"data": [ETO_ITEM]}

    _eto(monkeypatch, get)
    assert len(eto.fetch_jobs()) == 1


def test_nomado_tags_and_publication_date_survive_query_deduplication(monkeypatch):
    calls = []

    def get(_url, *, params):
        calls.append(params)
        return {"data": [NOMADO_ITEM]}

    _nomado(monkeypatch, get)
    jobs = nomado24.fetch_jobs()
    assert len(jobs) == 1 and len(calls) == 2
    job = jobs[0]
    assert job.title == NOMADO_ITEM["title"] and job.company == "Example"
    assert job.posted_at == NOMADO_ITEM["publishedAt"] and job.date_kind == "posted"
    assert job.remote and job.workplace_type == "remote" and job.eligibility == ""
    assert job.description_quality == "metadata" and "Python" in job.description
    assert "Anywhere" not in job.description


def test_nomado_query_failure_does_not_hide_other_results(monkeypatch):
    def get(_url, *, params):
        if params["q"] == "junior":
            raise RuntimeError("temporary outage")
        return {"data": [NOMADO_ITEM]}

    _nomado(monkeypatch, get)
    assert len(nomado24.fetch_jobs()) == 1


def _eto_page(page):
    items = [{**ETO_ITEM, "linkedinJobId": f"{page}-{index}"} for index in range(2)]
    return {"data": items, "pagination": {"totalPages": 2}}


@pytest.mark.parametrize("cap,expected", [(1, [1]), (3, [1, 2])])
def test_european_pagination_obeys_provider_total_and_configured_cap(monkeypatch, cap, expected):
    calls = []

    def get(_url, *, params):
        calls.append(params["page"])
        return _eto_page(params["page"])

    _eto(monkeypatch, get, pages=cap)
    monkeypatch.setattr(eto, "PAGE_SIZE", 2)
    monkeypatch.setattr(eto, "CATEGORIES", ("software-engineering",))
    assert len(eto.fetch_jobs()) == 2 * len(expected)
    assert calls == expected


def test_nomado_pagination_stops_after_a_short_page(monkeypatch):
    calls = []

    def get(_url, *, params):
        page = params["page"]
        calls.append(page)
        items = [{**NOMADO_ITEM, "slug": f"{page}-{index}"} for index in range(2 if page == 1 else 1)]
        return {"data": items}

    _nomado(monkeypatch, get, pages=3)
    monkeypatch.setattr(nomado24, "PAGE_SIZE", 2)
    assert len(nomado24._fetch_query("junior", 3)) == 3
    assert calls == [1, 2]


def test_european_first_seen_window_matches_api_supported_values():
    from app.sources.european_tech_opportunities import _first_seen_window

    assert _first_seen_window(1) == "24-hours"
    assert _first_seen_window(7) == "7-days"
    assert _first_seen_window(14) == "30-days"
    assert _first_seen_window(45) == ""


def test_enabled_sources_registers_both_international_sources():
    from app.sources import enabled_sources

    names = {name for name, _fetch in enabled_sources()}
    assert "european_tech_opportunities" in names
    assert "nomado24" in names


def test_international_sources_do_not_convert_generic_anywhere_labels_to_eligibility(monkeypatch):
    from app.sources import european_tech_opportunities as eto
    from app.sources import nomado24

    assert eto._safe_location("Remote worldwide", True) == "Remote (eligibility not supplied)"
    assert nomado24._safe_location("Anywhere", True) == "Remote (Germany/EU; applicant eligibility not supplied)"


def test_telegram_message_links_nomado24_attribution():
    from app.models import Job
    from app.telegram import format_message

    job = Job(
        source="nomado24",
        source_id="junior-python-role",
        title="Junior Python Developer",
        company="Example",
        location="Remote (Germany/EU; applicant eligibility not supplied)",
        url="https://www.nomado24.de/en/remote-jobs/job/junior-python-role",
        posted_at="2026-10-12T08:30:00Z",
        remote=True,
        workplace_type="remote",
    )
    message = format_message(job, "review", 75, [], ["Remote role does not confirm Egypt eligibility"])
    assert '<a href="https://www.nomado24.de">Nomado24</a>' in message
