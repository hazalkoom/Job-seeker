from types import SimpleNamespace
import pytest
from app.sources import rss_feeds

RSS = """<?xml version="1.0"?><rss version="2.0"><channel><item>
<title>Junior Backend Developer</title><link>https://working.example/jobs/1</link>
<description>{description}</description><pubDate>Mon, 12 Oct 2026 08:00:00 +0000</pubDate>
</item></channel></rss>"""
ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<title>Junior Python Developer</title><link rel="self" href="https://example.org/api/1"/>
<link rel="alternate" href="https://example.org/jobs/1"/>
<summary>Python and Django</summary><updated>2026-10-12T08:00:00Z</updated>
</entry></feed>"""


def _feeds(monkeypatch, feeds):
    monkeypatch.setattr(rss_feeds, "settings", SimpleNamespace(rss_feeds=feeds))


def _jobs(monkeypatch, description):
    _feeds(monkeypatch, (("Remote jobs", "https://example.org/remote-jobs.rss"),))
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: RSS.format(description=description))
    return rss_feeds.fetch_jobs()


def test_rss_failure_is_isolated_and_error_details_are_not_leaked(monkeypatch, caplog):
    _feeds(
        monkeypatch, (("Broken Feed", "https://broken.example/feed"), ("Working Feed", "https://working.example/feed"))
    )

    def fetch(url):
        if "broken.example" in url:
            raise RuntimeError("password=secret-value")
        return RSS.format(description="Python and Django")

    monkeypatch.setattr(rss_feeds, "get_text", fetch)
    jobs = rss_feeds.fetch_jobs()
    assert len(jobs) == 1 and jobs[0].source == "rss:working_feed"
    assert "Broken Feed" in caplog.text and "RuntimeError" in caplog.text
    assert "secret-value" not in caplog.text


def test_atom_prefers_alternate_link_and_preserves_update_semantics(monkeypatch):
    _feeds(monkeypatch, (("Example", "https://example.org/feed"),))
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: ATOM)
    job = rss_feeds.fetch_jobs()[0]
    assert job.url == "https://example.org/jobs/1"
    assert job.date_kind == "updated" and job.posted_at == "2026-10-12T08:00:00+00:00"


def test_remote_feed_does_not_imply_worldwide_eligibility(monkeypatch):
    job = _jobs(monkeypatch, "Junior Python developer role for a US employer.")[0]
    assert job.remote and job.eligibility == ""
    assert "eligibility not supplied" in job.location


def test_worldwide_customers_do_not_prove_candidate_eligibility(monkeypatch):
    job = _jobs(monkeypatch, "Python role supporting customers worldwide and offices in Egypt.")[0]
    assert job.eligibility == "" and "worldwide" not in job.location.casefold()


def test_explicit_worldwide_remote_work_is_preserved(monkeypatch):
    job = _jobs(monkeypatch, "Junior Python developer. Work from anywhere in the world.")[0]
    assert job.remote and job.eligibility == "Remote worldwide"


def test_feed_label_is_not_presented_as_the_employer(monkeypatch):
    assert _jobs(monkeypatch, "Python developer role")[0].company == "Unknown company"


def test_explicit_feed_region_overrides_worldwide_description(monkeypatch, job_factory):
    from app.matching import classify

    _feeds(monkeypatch, (("Remote feed", "https://example.org/feed"),))
    xml = RSS.format(description="Junior Python developer. Remote worldwide. 0-1 years of experience.")
    xml = xml.replace("</item>", "<region>USA Only</region></item>")
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: xml)
    job = rss_feeds.fetch_jobs()[0]
    assert job.eligibility == "USA Only" and job.location == "USA Only"
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "reject"


def test_explicit_anywhere_feed_region_is_retained(monkeypatch):
    _feeds(monkeypatch, (("Remote feed", "https://example.org/feed"),))
    xml = RSS.format(description="Junior Python developer.").replace(
        "</item>", "<region>Anywhere in the World</region></item>"
    )
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: xml)
    assert rss_feeds.fetch_jobs()[0].eligibility == "Remote worldwide"


def test_html_response_does_not_silently_become_empty_feed(monkeypatch):
    import pytest

    _feeds(monkeypatch, (("Example", "https://example.org/feed"),))
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: "<html><body>Unavailable</body></html>")
    with pytest.raises(RuntimeError, match="All configured RSS feeds failed"):
        rss_feeds.fetch_jobs()


def test_real_work_feed_proves_remote_arrangement_but_not_country(monkeypatch):
    _feeds(monkeypatch, (("Real Work From Anywhere", "https://www.realworkfromanywhere.com/rss.xml"),))
    monkeypatch.setattr(
        rss_feeds, "get_text", lambda _url: RSS.format(description="Junior Python and Django developer.")
    )
    job = rss_feeds.fetch_jobs()[0]
    assert job.remote and job.eligibility == "" and job.description_quality == "summary"


def test_python_feed_does_not_imply_remote_work(monkeypatch):
    _feeds(monkeypatch, (("Python.org Jobs", "https://www.python.org/jobs/feed/rss/"),))
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: RSS.format(description="Python development in Germany."))
    job = rss_feeds.fetch_jobs()[0]
    assert not job.remote and job.location == "Germany" and job.description_quality == "summary"


@pytest.mark.parametrize("region", ["Europe", "North America", "Japan - Remote"])
def test_explicit_regions_cannot_be_overridden_by_worldwide_prose(monkeypatch, job_factory, region):
    from app.matching import classify

    _feeds(monkeypatch, (("Remote feed", "https://example.org/feed"),))
    xml = RSS.format(description="Junior Python developer. Work from anywhere. 0-1 years of experience.")
    xml = xml.replace("</item>", f"<region>{region}</region></item>")
    monkeypatch.setattr(rss_feeds, "get_text", lambda _url: xml)
    job = rss_feeds.fetch_jobs()[0]
    job.posted_at = job_factory().posted_at
    assert classify(job)[0] == "reject"
