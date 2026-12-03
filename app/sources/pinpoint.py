"""Pinpoint metadata joined to RSS publication dates by exact job identity."""

from urllib.parse import urlparse
from app.config import settings
from app.models import Job
from app.sources.common import clean_html, collect_boards, get_json, get_text, map_jobs, normalize_job, required_records
from app.sources.feed_xml import child_text, entry_date, entry_link, feed_items, parse_feed_date

SECTIONS = ("description", "key_responsibilities", "skills_knowledge_expertise", "benefits")


def _feed_job_id(item):
    parts = urlparse(entry_link(item) or child_text(item, "guid")).path.strip("/").split("/")
    return parts[1] if len(parts) == 2 and parts[0] == "jobs" and parts[1].isdigit() else ""


def _posting_dates(text):
    dates = {}
    for item in feed_items(text):
        identifier = _feed_job_id(item)
        value, kind = entry_date(item)
        if identifier:
            dates[identifier] = (parse_feed_date(value), kind)
    return dates


def _job_id(item):
    job = item.get("job")
    return str(job.get("id") or "") if isinstance(job, dict) else ""


def _location(item):
    place = item.get("location")
    if not isinstance(place, dict):
        return ""
    return ", ".join(dict.fromkeys(str(place[k]).strip() for k in ("city", "province", "name") if place.get(k)))


def _parse(item, company, slug, dates):
    posted_at, kind = dates.get(_job_id(item), ("", "unknown"))
    return normalize_job(
        source=f"pinpoint:{slug}",
        source_id=item.get("id"),
        title=item.get("title"),
        company=company,
        location=_location(item),
        url=item.get("url"),
        description="\n\n".join(clean_html(item.get(key)) for key in SECTIONS),
        posted_at=posted_at,
        date_kind=kind,
        remote=item.get("workplace_type") == "remote",
        workplace_type=item.get("workplace_type", "unknown"),
        employment_type=item.get("employment_type_text") or item.get("employment_type", ""),
        description_quality="full",
    )


def _read_board(company, slug):
    base = f"https://{slug}.pinpointhq.com"
    items = required_records(get_json(f"{base}/postings.json"), "data")
    dates = _posting_dates(get_text(f"{base}/jobs.rss"))
    return map_jobs(items, _parse, company, slug, dates)


def fetch_jobs() -> list[Job]:
    return collect_boards(settings.pinpoint_boards, _read_board)
