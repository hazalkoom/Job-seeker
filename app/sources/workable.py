"""Public Workable widget listings and job descriptions."""

import httpx
from app.config import settings
from app.matching import is_relevant_title
from app.matching.dates import posting_age
from app.sources.common import clean_html, collect_boards, first, get_json, map_jobs, normalize_job, records


def _description(item, slug):
    if item.get("description"):
        return clean_html(item["description"])
    identifier = first(item, "shortcode", "id")
    if not identifier or not posting_age(first(item, "published_on", "created_at"))[0]:
        return ""
    try:
        detail = get_json(f"https://apply.workable.com/api/v2/accounts/{slug}/jobs/{identifier}")
        return " ".join(clean_html(detail.get(key)) for key in ("description", "requirements", "benefits"))
    except (httpx.HTTPError, ValueError):
        return ""


def _parse(item, company, slug):
    location = ", ".join(str(item.get(key) or "") for key in ("city", "country") if item.get(key))
    description = _description(item, slug)
    return normalize_job(
        source=f"workable:{slug}",
        source_id=first(item, "shortcode", "id", "url"),
        title=item.get("title"),
        company=company,
        location=location,
        url=first(item, "url", "shortlink"),
        description=description,
        posted_at=first(item, "published_on", "created_at"),
        date_kind="posted" if item.get("published_on") else "unknown",
        remote=bool(item.get("telecommute")) or "remote" in f"{location} {item.get('title', '')}".casefold(),
        eligibility=location,
        description_quality="full" if description else "unknown",
    )


def _read_board(company, slug):
    data = get_json(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
    return map_jobs(
        [item for item in records(data, "jobs") if is_relevant_title(item.get("title", ""))], _parse, company, slug
    )


def fetch_jobs():
    return collect_boards(settings.workable_accounts, _read_board)
