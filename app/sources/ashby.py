"""Public Ashby job board feed."""

from app.config import settings
from app.sources.common import collect_boards, first, get_json, map_jobs, normalize_job, records


def _parse(item, company, slug):
    published = first(item, "publishedAt", "publishedDate")
    location = first(item, "location", "locationName")
    return normalize_job(
        source=f"ashby:{slug}",
        source_id=first(item, "id", "jobId", "jobUrl"),
        title=item.get("title"),
        company=company,
        location=location,
        url=first(item, "jobUrl", "applyUrl", "url"),
        description=first(item, "descriptionHtml", "description"),
        posted_at=published or item.get("updatedAt"),
        date_kind="posted" if published else "updated",
        remote=bool(item.get("isRemote")) or "remote" in str(location).casefold(),
        eligibility=location,
        employment_type=item.get("employmentType", ""),
        description_quality="full",
    )


def _read_board(company, slug):
    return map_jobs(
        records(get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}"), "jobs"), _parse, company, slug
    )


def fetch_jobs():
    return collect_boards(settings.ashby_boards, _read_board)
