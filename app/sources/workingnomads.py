"""Working Nomads officially linked free subset; one GET without premium access."""

from app.models import Job
from app.sources.common import get_json, map_jobs, normalize_job, required_records

URL = "https://www.workingnomads.com/api/exposed_jobs/"


def _parse(item):
    return normalize_job(
        source="workingnomads",
        source_id=item.get("url"),
        title=item.get("title"),
        company=item.get("company_name"),
        location=item.get("location"),
        url=item.get("url"),
        description=item.get("description"),
        posted_at=item.get("pub_date"),
        remote=True,
        eligibility=item.get("location", ""),
        description_quality="full",
    )


def fetch_jobs() -> list[Job]:
    return map_jobs(required_records(get_json(URL)), _parse)
