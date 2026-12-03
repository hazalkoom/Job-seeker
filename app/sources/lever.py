"""Public Lever postings, including structured description sections."""

from app.config import settings
from app.sources.common import collect_boards, first, get_json, map_jobs, normalize_job, records


def _description(item):
    sections = [str(item.get(key) or "") for key in ("description", "descriptionPlain", "additional", "opening")]
    sections.extend(str(section.get("content", "")) for section in records(item, "lists"))
    return " ".join(sections)


def _parse(item, company, slug):
    categories = item.get("categories") or {}
    location = categories.get("location", "") if isinstance(categories, dict) else ""
    arrangement = str(item.get("workplaceType") or "")
    return normalize_job(
        source=f"lever:{slug}",
        source_id=item.get("id"),
        title=item.get("text"),
        company=company,
        location=location,
        url=first(item, "hostedUrl", "applyUrl"),
        description=_description(item),
        posted_at=item.get("createdAt") or item.get("updatedAt"),
        date_kind="posted" if item.get("createdAt") else "updated",
        workplace_type=arrangement,
        remote=arrangement == "remote" or "remote" in str(location).casefold(),
        eligibility=location,
        employment_type=categories.get("commitment", ""),
        description_quality="full",
    )


def _read_board(company, slug):
    return map_jobs(
        records(get_json(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})), _parse, company, slug
    )


def fetch_jobs():
    return collect_boards(settings.lever_sites, _read_board)
