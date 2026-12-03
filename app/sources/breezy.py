"""Public Breezy HR positions."""

from app.config import settings
from app.sources.common import collect_boards, first, get_json, map_jobs, normalize_job, records


def _parse(item, company, slug):
    location = item.get("location") or {}
    remote = bool(location.get("is_remote")) if isinstance(location, dict) else False
    location = str(first(location, "name", "city")) if isinstance(location, dict) else str(location)
    description = str(item.get("description") or "")
    return normalize_job(
        source=f"breezy:{slug}",
        source_id=first(item, "id", "friendly_id", "url"),
        title=first(item, "name", "title"),
        company=company,
        location=location,
        url=first(item, "url", default=f"https://{slug}.breezy.hr/p/{item.get('friendly_id', '')}"),
        description=description,
        posted_at=first(item, "published_date", "creation_date"),
        remote=remote or "remote" in location.casefold(),
        eligibility=location,
        description_quality="full" if len(description) >= 180 else "summary",
    )


def _read_board(company, slug):
    data = get_json(f"https://{slug}.breezy.hr/json")
    return map_jobs(records(data, "positions") if isinstance(data, dict) else records(data), _parse, company, slug)


def fetch_jobs():
    return collect_boards(settings.breezy_companies, _read_board)
