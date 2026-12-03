"""One public Remotive catalogue request per cycle, preserving listing evidence."""

from app.sources.common import get_json, map_jobs, normalize_job

URL = "https://remotive.com/api/remote-jobs"


def _parse(item):
    return normalize_job(
        source="remotive",
        source_id=item.get("id"),
        title=item.get("title"),
        company=item.get("company_name"),
        location=item.get("candidate_required_location"),
        url=item.get("url"),
        description=item.get("description"),
        posted_at=item.get("publication_date"),
        remote=True,
        employment_type=item.get("job_type", ""),
        eligibility=item.get("candidate_required_location", ""),
        description_quality="full",
    )


def fetch_jobs():
    data = get_json(URL)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ValueError("Remotive response must contain a jobs list")
    return map_jobs([item for item in data["jobs"] if isinstance(item, dict)], _parse)
