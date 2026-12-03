"""Paged public Arbeitnow feed."""

from app.config import settings
from app.sources.common import get_json, map_jobs, normalize_job, records

URL = "https://www.arbeitnow.com/api/job-board-api"


def _parse(item):
    return normalize_job(
        source="arbeitnow",
        source_id=item.get("slug") or item.get("url"),
        title=item.get("title"),
        company=item.get("company_name"),
        location=item.get("location"),
        url=item.get("url"),
        description=item.get("description"),
        posted_at=item.get("created_at"),
        remote=bool(item.get("remote")),
        employment_type=item.get("job_types", ""),
        description_quality="full",
    )


def fetch_jobs():
    jobs = []
    for page in range(1, settings.source_max_pages + 1):
        items = records(get_json(URL, params={"page": page}), "data")
        if not items:
            break
        jobs.extend(map_jobs(items, _parse))
    return jobs
