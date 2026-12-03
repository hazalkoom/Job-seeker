"""Public RemoteOK feed."""

from app.sources.common import get_json, map_jobs, normalize_job, records

URL = "https://remoteok.com/api"


def _parse(item):
    if not item.get("id") or not item.get("position"):
        return None
    return normalize_job(
        source="remoteok",
        source_id=item["id"],
        title=item["position"],
        company=item.get("company"),
        location=item.get("location"),
        url=item.get("url"),
        description=item.get("description"),
        posted_at=item.get("date"),
        remote=True,
        employment_type=item.get("employment_type", ""),
        description_quality="full",
    )


def fetch_jobs():
    return map_jobs(records(get_json(URL)), _parse)
