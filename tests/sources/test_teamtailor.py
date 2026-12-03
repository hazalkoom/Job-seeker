from types import SimpleNamespace
import pytest
from app.sources import teamtailor
from app.sources.feed_xml import feed_items

ITEM = """<item><title>Junior Python Developer</title><link>https://example.teamtailor.com/jobs/1-python</link>
<guid>one</guid><description>Python and Django. 0-1 years of experience.</description>
<pubDate>Tue, 01 Dec 2026 08:00:00 +0000</pubDate><remoteStatus>{workplace}</remoteStatus>
<tt:locations><tt:location><tt:city>Cairo</tt:city><tt:country>Egypt</tt:country></tt:location>
<tt:location><tt:city>Dubai</tt:city><tt:country>UAE</tt:country></tt:location></tt:locations></item>"""
FEED = '<rss xmlns:tt="https://teamtailor.com/locations"><channel>{items}</channel></rss>'


def _xml(workplace="hybrid"):
    return FEED.format(items=ITEM.format(workplace=workplace))


def _setup(monkeypatch, get):
    monkeypatch.setattr(teamtailor, "settings", SimpleNamespace(teamtailor_companies=(("Example", "example"),)))
    monkeypatch.setattr(teamtailor, "get_text", get)


@pytest.mark.parametrize("workplace,remote", [("hybrid", False), ("onsite", False), ("remote", True), ("fully", True)])
def test_preserves_namespaced_locations_dates_and_workplace(monkeypatch, workplace, remote):
    _setup(monkeypatch, lambda _url: _xml(workplace))
    job = teamtailor.fetch_jobs()[0]
    assert job.location == "Cairo, Egypt; Dubai, UAE" and job.company == "Example"
    assert job.remote is remote and job.workplace_type == ("remote" if remote else workplace)
    assert job.posted_at == "2026-12-01T08:00:00+00:00" and job.date_kind == "posted"
    assert job.description_quality == "full" and job.eligibility == ""


def test_missing_item_date_does_not_inherit_channel_build_date(monkeypatch):
    xml = _xml().replace("<pubDate>Tue, 01 Dec 2026 08:00:00 +0000</pubDate>", "")
    xml = xml.replace("<channel>", "<channel><lastBuildDate>2026-12-03</lastBuildDate>")
    _setup(monkeypatch, lambda _url: xml)
    job = teamtailor.fetch_jobs()[0]
    assert job.posted_at == "" and job.date_kind == "unknown"


def test_bad_xml_board_does_not_discard_healthy_board(monkeypatch):
    def get(url):
        return "<broken" if "broken" in url else _xml()

    _setup(monkeypatch, get)
    boards = (("Broken", "broken"), ("Example", "example"))
    monkeypatch.setattr(teamtailor, "settings", SimpleNamespace(teamtailor_companies=boards))
    assert len(teamtailor.fetch_jobs()) == 1


def test_total_board_failure_is_visible(monkeypatch):
    _setup(monkeypatch, lambda _url: "<html/>")
    with pytest.raises(RuntimeError, match="All configured boards failed"):
        teamtailor.fetch_jobs()


def test_empty_board_is_valid(monkeypatch):
    _setup(monkeypatch, lambda _url: FEED.format(items=""))
    assert teamtailor.fetch_jobs() == []


def test_namespaced_xml_helpers_keep_employer_field():
    xml = _xml().replace("</item>", "<company_name>Actual Employer</company_name></item>")
    item = feed_items(xml)[0]
    assert teamtailor._parse(item, "Fallback", "example").company == "Actual Employer"
