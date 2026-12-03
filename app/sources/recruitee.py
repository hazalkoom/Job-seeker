"""Public Recruitee offers."""

from app.config import settings
from app.sources.common import collect_boards, first, get_json, map_jobs, normalize_job, records


def _posting_url(item, slug):
    return first(
        item,
        "careers_url",
        "careers_apply_url",
        "url",
        default=f"https://{slug}.recruitee.com/o/{item.get('slug', '')}",
    )


def _parse(item, company, slug):
    location = str(first(item, "location", "city", "country"))
    description = " ".join(str(item.get(key) or "") for key in ("description", "requirements"))
    return normalize_job(
        source=f"recruitee:{slug}",
        source_id=first(item, "id", "slug"),
        title=item.get("title"),
        company=company,
        location=location,
        url=_posting_url(item, slug),
        description=description,
        posted_at=first(item, "published_at", "created_at"),
        remote=bool(item.get("remote")) or "remote" in location.casefold(),
        eligibility=location,
        description_quality="full" if len(description.strip()) >= 180 else "summary",
    )


def _read_board(company, slug):
    return map_jobs(records(get_json(f"https://{slug}.recruitee.com/api/offers"), "offers"), _parse, company, slug)


def fetch_jobs():
    return collect_boards(settings.recruitee_companies, _read_board)
