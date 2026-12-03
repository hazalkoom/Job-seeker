"""Documented 4dayweek v2 jobs, preserving job-level candidate countries."""

import json
import logging
import httpx
from app.config import settings
from app.models import Job
from app.sources.common import get_json, map_jobs, normalize_job, records, required_records, unique_jobs

URL = "https://4dayweek.io/api/v2/jobs"
LOG = logging.getLogger(__name__)
PAGE_SIZE = 100


def _locations(item):
    return records(item, "locations")


def _location(item):
    places = [
        ", ".join(str(place.get(k) or "") for k in ("city", "country") if place.get(k)) for place in _locations(item)
    ]
    return "; ".join(places)


def _countries(item):
    return list(
        dict.fromkeys(
            str(place["country"]).strip()
            for place in _locations(item)
            if place.get("country") and place.get("work_arrangement", item.get("work_arrangement")) == "remote"
        )
    )


def _parse(item):
    company = item.get("company") or {}
    remote = item.get("work_arrangement") == "remote"
    return normalize_job(
        source="fourdayweek",
        source_id=item.get("id"),
        title=item.get("title"),
        company=company.get("name") if isinstance(company, dict) else "",
        location=_location(item),
        url=item.get("url"),
        description=item.get("description"),
        posted_at=item.get("posted_at"),
        remote=remote,
        workplace_type=item.get("work_arrangement", "unknown"),
        eligibility="countries:v1:" + json.dumps(_countries(item)) if remote else "",
        employment_type=item.get("contract_type", ""),
        description_quality="full",
    )


def _read_query(country):
    jobs, seen = [], set()
    for page in range(1, settings.source_max_pages + 1):
        params = {"page": page, "limit": PAGE_SIZE, "work_arrangement": "remote"}
        if country:
            params["country"] = country
        data = get_json(URL, params=params)
        items = required_records(data, "data")
        parsed = map_jobs(items, _parse)
        identifiers = {job.source_id for job in parsed}
        if not items or identifiers and identifiers <= seen:
            break
        jobs.extend(parsed)
        seen.update(identifiers)
        if data.get("has_more") is not True:
            break
    return jobs


def fetch_jobs() -> list[Job]:
    jobs, successes = [], 0
    for country in ("Egypt", ""):
        try:
            jobs.extend(_read_query(country))
            successes += 1
        except (httpx.HTTPError, ValueError, TypeError):
            LOG.warning("A 4dayweek query failed")
    if not successes:
        raise RuntimeError("All 4dayweek queries failed")
    return unique_jobs(jobs)
