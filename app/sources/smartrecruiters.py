"""Paged public SmartRecruiters listings and public description references."""

import httpx
from app.config import settings
from app.matching import is_relevant_title
from app.sources.common import collect_boards, get_json, map_jobs, normalize_job, records


def _description(item):
    reference = str(item.get("ref") or "")
    if not reference.startswith("https://api.smartrecruiters.com/"):
        return ""
    try:
        details = get_json(reference)
        sections = details.get("jobAd", {}).get("sections", {})
        return " ".join(str(section.get("text", "")) for section in sections.values() if isinstance(section, dict))
    except (httpx.HTTPError, ValueError, AttributeError):
        return ""


def _parse(item, company, slug):
    location = item.get("location") or {}
    description = _description(item)
    return normalize_job(
        source=f"smartrecruiters:{slug}",
        source_id=item.get("id"),
        title=item.get("name"),
        company=company,
        location=", ".join(str(location.get(k)) for k in ("city", "country") if location.get(k)),
        url=f"https://jobs.smartrecruiters.com/{slug}/{item.get('id')}",
        description=description,
        posted_at=item.get("releasedDate") or item.get("createdOn"),
        date_kind="posted" if item.get("releasedDate") else "unknown",
        remote=bool(location.get("remote")),
        eligibility=", ".join(str(location.get(k)) for k in ("city", "country") if location.get(k)),
        description_quality="full" if description else "metadata",
    )


def _read_board(company, slug):
    jobs = []
    for page in range(settings.source_max_pages):
        data = get_json(
            f"https://api.smartrecruiters.com/v1/companies/{slug}/postings", params={"limit": 100, "offset": page * 100}
        )
        items = records(data, "content")
        jobs.extend(
            map_jobs([item for item in items if is_relevant_title(item.get("name", ""))], _parse, company, slug)
        )
        if len(items) < 100:
            break
    return jobs


def fetch_jobs():
    return collect_boards(settings.smartrecruiters_companies, _read_board)
