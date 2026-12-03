"""Paged Nomado24 metadata searches; remote does not imply Egypt eligibility."""

import logging
import re
from app.config import settings
from app.sources.common import first, get_json, map_jobs, normalize_job, records, unique_jobs

URL = "https://api.nomado24.de/api/public/v1/jobs"
PAGE_SIZE = 100
LOG = logging.getLogger(__name__)


def _work_arrangement(item):
    value = str(first(item, "workArrangement", "work_arrangement")).casefold()
    if item.get("remote") is True or value == "remote":
        return True, "remote"
    return False, "hybrid" if "hybrid" in value else "onsite" if value in {"onsite", "on-site", "office"} else "unknown"


def _fetch_query(query, max_pages):
    found = []
    for page in range(1, max_pages + 1):
        params = {"page": page, "per_page": PAGE_SIZE, "language": settings.nomado24_language}
        if query:
            params["q"] = query
        try:
            items = records(get_json(URL, params=params), "data")
        except Exception:
            LOG.warning("Nomado24 query page %s failed", page)
            break
        found.extend(items)
        if len(items) < PAGE_SIZE:
            break
    return found


def _description(item):
    tags = item.get("tags") or []
    if isinstance(tags, list):
        tags = ", ".join(
            str(tag)
            for tag in tags
            if not re.fullmatch(r"worldwide|anywhere|global(?:ly)?|all countries", str(tag), re.I)
        )
    parts = [f"Tags: {tags}"] if tags else []
    return ". ".join(parts + ([f"Listed source: {item['source']}"] if item.get("source") else []))


def _safe_location(location, remote):
    if remote and re.search(r"worldwide|anywhere|globally|global", location, re.I):
        return "Remote (Germany/EU; applicant eligibility not supplied)"
    return location


def _parse(item):
    remote, arrangement = _work_arrangement(item)
    location = str(item.get("location") or "")
    location = _safe_location(location, remote)
    return normalize_job(
        source="nomado24",
        source_id=first(item, "slug", "url"),
        title=item.get("title"),
        company=first(item, "companyName", "company_name"),
        location=location,
        url=item.get("url"),
        description=_description(item),
        posted_at=first(item, "publishedAt", "published_at"),
        remote=remote,
        workplace_type=arrangement,
        employment_type=first(item, "employmentType", "employment_type"),
        eligibility="",
        description_quality="metadata",
    )


def fetch_jobs():
    queries = settings.nomado24_search_terms or ("developer", "engineer")
    return unique_jobs(
        job for query in queries for job in map_jobs(_fetch_query(query, settings.nomado24_max_pages), _parse)
    )
