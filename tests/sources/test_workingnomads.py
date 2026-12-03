import pytest
from app.matching import classify
from app.sources import workingnomads

ITEM = {
    "url": "https://www.workingnomads.com/job/go/42/",
    "title": "Junior Python Backend Developer",
    "company_name": "Example",
    "location": "Egypt",
    "pub_date": "2026-12-01T08:00:00Z",
    "description": "Python and Django. 0-1 years of experience.",
}


def test_one_public_subset_request_and_original_fields(monkeypatch):
    calls = []

    def get(url):
        calls.append(url)
        return [ITEM, None, {"title": "Missing URL"}]

    monkeypatch.setattr(workingnomads, "get_json", get)
    jobs = workingnomads.fetch_jobs()
    assert len(jobs) == 1 and calls == [workingnomads.URL]
    job = jobs[0]
    assert job.url == ITEM["url"] and job.posted_at == ITEM["pub_date"]
    assert job.remote and job.eligibility == "Egypt" and job.description_quality == "full"


def test_source_country_exclusion_beats_worldwide_marketing(job_factory):
    job = workingnomads._parse({**ITEM, "location": "USA", "description": ITEM["description"] + " Work from anywhere."})
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "reject"


def test_missing_country_is_not_a_worldwide_promise(job_factory):
    job = workingnomads._parse({**ITEM, "location": None})
    job.posted_at = job_factory().posted_at
    assert job.eligibility == "" and classify(job)[0] == "review"


def test_missing_pub_date_does_not_become_fetch_or_update_time():
    job = workingnomads._parse({**ITEM, "pub_date": None, "updated_at": "2026-12-03"})
    assert job.posted_at == "" and job.date_kind == "unknown"


@pytest.mark.parametrize("data", [{}, {"jobs": []}, None])
def test_bad_public_subset_shape_is_visible(monkeypatch, data):
    monkeypatch.setattr(workingnomads, "get_json", lambda _url: data)
    with pytest.raises(ValueError, match="record list"):
        workingnomads.fetch_jobs()


def test_valid_empty_free_subset(monkeypatch):
    monkeypatch.setattr(workingnomads, "get_json", lambda _url: [])
    assert workingnomads.fetch_jobs() == []


@pytest.mark.parametrize("location", ["Europe", "EU", "North America", "Japan - Remote", "Portugal, Serbia"])
def test_explicit_regions_and_countries_override_worldwide_text(job_factory, location):
    job = workingnomads._parse(
        {**ITEM, "location": location, "description": ITEM["description"] + " Work from anywhere in the world."}
    )
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "reject"
