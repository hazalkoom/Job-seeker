"""Public Teamtailor RSS with explicit workplace and namespaced location data."""

from app.config import settings
from app.models import Job
from app.sources.common import collect_boards, get_text, normalize_job
from app.sources.feed_xml import child_text, entry_date, entry_link, feed_items, parse_feed_date

NS = "{https://teamtailor.com/locations}"
WORKPLACES = {"fully": "remote", "remote": "remote", "hybrid": "hybrid", "onsite": "onsite", "none": "onsite"}


def _location(item):
    nodes = item.findall(f"./{NS}locations/{NS}location")
    places = [
        ", ".join(filter(None, (child_text(node, "city"), child_text(node, "country")))) or child_text(node, "name")
        for node in nodes
    ]
    return "; ".join(filter(None, places))


def _parse(item, company, slug):
    workplace = WORKPLACES.get(child_text(item, "remotestatus").casefold(), "unknown")
    date, kind = entry_date(item)
    return normalize_job(
        source=f"teamtailor:{slug}",
        source_id=child_text(item, "guid") or entry_link(item),
        title=child_text(item, "title"),
        company=child_text(item, "company_name") or company,
        location=_location(item),
        url=entry_link(item),
        description=child_text(item, "description", "encoded"),
        posted_at=parse_feed_date(date),
        date_kind=kind,
        remote=workplace == "remote",
        workplace_type=workplace,
        description_quality="full",
    )


def _read_board(company, slug):
    return [
        job
        for item in feed_items(get_text(f"https://{slug}.teamtailor.com/jobs.rss"))
        if (job := _parse(item, company, slug))
    ]


def fetch_jobs() -> list[Job]:
    return collect_boards(settings.teamtailor_companies, _read_board)
