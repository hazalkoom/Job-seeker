"""Cursor-paginated public Jobicy feed."""

from app.config import settings
from app.sources.common import first, get_json, map_jobs, normalize_job, records, unique_jobs

URL = "https://jobicy.com/api/v2/remote-jobs"


def _parse(item):
    return normalize_job(
        source="jobicy",
        source_id=first(item, "id", "jobSlug"),
        title=item.get("jobTitle"),
        company=item.get("companyName"),
        location=item.get("jobGeo"),
        url=item.get("url"),
        description=first(item, "jobDescription", "jobExcerpt"),
        posted_at=item.get("pubDate"),
        remote=True,
        employment_type=item.get("jobType", ""),
        eligibility=item.get("jobGeo", ""),
        description_quality="full" if item.get("jobDescription") else "summary",
    )


def fetch_jobs():
    jobs, cursor = [], None
    for _ in range(settings.source_max_pages):
        params = {"count": 200, **({"cursor": cursor} if cursor else {})}
        data = get_json(URL, params=params)
        if not isinstance(data, dict) or data.get("success") is False:
            raise ValueError("Jobicy returned an unsuccessful response")
        jobs.extend(map_jobs(records(data, "jobs"), _parse))
        cursor = data.get("nextCursor")
        if not cursor:
            break
    return unique_jobs(jobs)
