"""Public Greenhouse boards with full descriptions where available."""

import httpx
from app.config import settings
from app.matching import is_relevant_title
from app.matching.dates import posting_age
from app.sources.common import clean_html, collect_boards, get_json, map_jobs, normalize_job, records


def _description(item, slug):
    description = clean_html(item.get("content"))
    if not description and item.get("id") and posting_age(item.get("first_published") or item.get("updated_at"))[0]:
        try:
            detail = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{item['id']}")
            return clean_html(detail.get("content"))
        except (httpx.HTTPError, ValueError, KeyError):
            return ""
    return description


def _parse(item, company, slug):
    description = _description(item, slug)
    location = item.get("location") or {}
    location = location.get("name", "") if isinstance(location, dict) else str(location)
    return normalize_job(
        source=f"greenhouse:{slug}",
        source_id=item.get("id"),
        title=item.get("title"),
        company=company,
        location=location,
        url=item.get("absolute_url"),
        description=description,
        posted_at=item.get("first_published") or item.get("updated_at"),
        date_kind="posted" if item.get("first_published") else "updated",
        remote=any(term in location.casefold() for term in ("remote", "home based", "home-based", "worldwide", "emea")),
        eligibility=location,
        description_quality="full" if description else "unknown",
    )


def _read_board(company, slug):
    payload = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"})
    items = [item for item in records(payload, "jobs") if is_relevant_title(item.get("title", ""))]
    return map_jobs(items, _parse, company, slug)


def fetch_jobs():
    return collect_boards(settings.greenhouse_boards, _read_board)
