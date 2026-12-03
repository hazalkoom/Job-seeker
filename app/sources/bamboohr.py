"""Public BambooHR careers listings."""

from app.config import settings
from app.sources.common import collect_boards, first, get_json, map_jobs, normalize_job, records


def _location(item):
    location = item.get("location") or {}
    if isinstance(location, dict):
        return ", ".join(str(location.get(key)) for key in ("city", "state", "country") if location.get(key))
    return str(location)


def _remote(item, location):
    return (
        bool(item.get("isRemote"))
        or str(item.get("atsLocation", "")).casefold() == "remote"
        or "remote" in location.casefold()
    )


def _parse(item, company, slug):
    if not item.get("id"):
        return None
    location = _location(item)
    description = str(first(item, "description", "departmentLabel"))
    return normalize_job(
        source=f"bamboohr:{slug}",
        source_id=item["id"],
        title=first(item, "jobOpeningName", "title"),
        company=company,
        location=location,
        url=f"https://{slug}.bamboohr.com/careers/{item['id']}",
        description=description,
        posted_at=first(item, "datePosted", "createdDate"),
        remote=_remote(item, location),
        eligibility=location,
        description_quality="full" if len(description) >= 180 else "summary",
    )


def _read_board(company, slug):
    return map_jobs(records(get_json(f"https://{slug}.bamboohr.com/careers/list"), "result"), _parse, company, slug)


def fetch_jobs():
    return collect_boards(settings.bamboohr_companies, _read_board)
