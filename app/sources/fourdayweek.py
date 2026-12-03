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


def _location(item):
    places = [
        ", ".join(str(place.get(k) or "") for k in ("city", "country") if place.get(k))
        for place in records(item, "locations")
    ]
    return "; ".join(places)


def _countries(item):
    return list(
        dict.fromkeys(
            str(place["country"]).strip()
            for place in records(item, "locations")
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


def _read_page(country, page):
    params = {"page": page, "limit": PAGE_SIZE, "work_arrangement": "remote"}
    if country:
        params["country"] = country
    data = get_json(URL, params=params)
    return required_records(data, "data"), data.get("has_more") is True


def _query_pages(country):
    for page in range(1, settings.source_max_pages + 1):
        try:
            yield _read_page(country, page)
        except (httpx.HTTPError, ValueError, TypeError):
            if page == 1:
                raise
            LOG.warning("4dayweek pagination stopped after a partial query")
            break


def _read_query(country):
    jobs, seen = [], set()
    for items, has_more in _query_pages(country):
        parsed = map_jobs(items, _parse)
        identifiers = {job.source_id for job in parsed}
        if not items or identifiers and identifiers <= seen:
            break
        jobs.extend(parsed)
        seen.update(identifiers)
        if not has_more:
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
