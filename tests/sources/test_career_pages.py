from dataclasses import replace
import json
import httpx
from app.sources import career_pages, structured


def _response(url, text, status=200):
    return httpx.Response(status, text=text, request=httpx.Request("GET", url))


def _posting():
    return {
        "@type": "JobPosting",
        "title": "Junior Python Developer",
        "url": "https://example.org/jobs/one",
        "description": "Python role",
        "datePosted": "2026-12-01",
        "jobLocationType": "TELECOMMUTE",
        "hiringOrganization": {"name": "Example"},
        "applicantLocationRequirements": {"@type": "Country", "name": "Egypt"},
    }


def test_structured_graph_keeps_employer_date_and_country():
    item = {"@graph": [{"itemListElement": [{"@type": "ListItem", "item": _posting()}]}]}
    jobs = structured.structured_jobs('<script type="application/ld+json">' + json.dumps(item) + "</script>")
    job = structured.parse_posting(jobs[0], "Unknown", "https://example.org/careers")
    assert job.company == "Example" and job.eligibility == "Egypt"
    assert job.date_kind == "posted" and job.remote


def test_crawler_obeys_robots_and_follows_only_same_host_job_links(monkeypatch):
    pages = {
        "/robots.txt": "User-agent: *\nDisallow: /jobs/private",
        "/careers": '<a href="/jobs/one">Job</a><a href="/jobs/private">Private</a><a href="https://other.org/jobs/two">Other</a>',
        "/jobs/one": '<script type="application/ld+json">' + json.dumps(_posting()) + "</script>",
    }
    calls = []

    def fetch(url):
        calls.append(url)
        return _response(url, pages[httpx.URL(url).path])

    monkeypatch.setattr(career_pages, "get_response", fetch)
    monkeypatch.setattr(career_pages.time, "sleep", lambda _seconds: None)
    jobs = career_pages._crawl_site("Example", "https://example.org/careers")
    assert len(jobs) == 1
    assert not any("/private" in url or "other.org" in url for url in calls)


def test_crawler_page_limit_is_enforced(monkeypatch):
    monkeypatch.setattr(career_pages, "settings", replace(career_pages.settings, career_page_limit=1))
    calls = []

    def fetch(url):
        calls.append(url)
        return _response(
            url, "User-agent: *\nAllow: /" if url.endswith("robots.txt") else '<a href="/jobs/two">Next</a>'
        )

    monkeypatch.setattr(career_pages, "get_response", fetch)
    monkeypatch.setattr(career_pages.time, "sleep", lambda _seconds: None)
    assert career_pages._crawl_site("Example", "https://example.org/careers") == []
    assert len(calls) == 2


def test_crawler_does_not_visit_application_or_login_links():
    html = '<a href="/jobs/one/apply">Apply</a><a href="/jobs/login">Login</a><a href="/jobs/one">Role</a>'
    assert career_pages._links(html, "https://example.org/careers", "https://example.org") == [
        "https://example.org/jobs/one"
    ]
