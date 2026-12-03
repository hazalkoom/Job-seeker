"""Egypt-filtered Himalayas searches preserving structured restrictions."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
from app.config import settings
from app.sources.common import first, get_json, normalize_job, records, unique_jobs
from app.urls import ats_posting_key

URL = "https://himalayas.app/jobs/api/search"
SEARCHES = (
    "node.js developer",
    "django developer",
    "fastapi developer",
    "angular developer",
    "react developer",
    "junior backend developer",
    "junior software engineer",
    "python developer",
    "software internship",
)
LOG = logging.getLogger(__name__)


def _country(country):
    if isinstance(country, dict):
        return {
            "alpha2": str(country.get("alpha2") or "").strip().upper(),
            "name": str(country.get("name") or "").strip(),
            "slug": str(country.get("slug") or "").strip(),
        }
    if isinstance(country, str):
        return {
            "alpha2": country.upper() if len(country) == 2 else "",
            "name": country if len(country) != 2 else "",
            "slug": "",
        }
    return None


def _country_records(value):
    if not isinstance(value, list):
        return None
    countries = [_country(country) for country in value]
    return None if None in countries else countries


def _eligibility_metadata(item):
    countries = _country_records(item.get("locationRestrictions"))
    timezones = item.get("timezoneRestrictions")
    timezones = [str(value).strip() for value in timezones] if isinstance(timezones, list) else None
    payload = {
        "provider": "himalayas",
        "locationRestrictionsPresent": countries is not None,
        "locationRestrictions": countries,
        "timezoneRestrictionsPresent": timezones is not None,
        "timezoneRestrictions": timezones,
    }
    return "himalayas:v1:" + json.dumps(payload, separators=(",", ":"), sort_keys=True)


def _location(item):
    explicit = first(item, "workLocation", "officeLocation", "location")
    if isinstance(explicit, dict):
        return str(first(explicit, "name", "label", "country", default="Remote"))
    if isinstance(explicit, list):
        return ", ".join(str(value.get("name", "") if isinstance(value, dict) else value) for value in explicit)
    if explicit:
        return str(explicit)
    countries = _country_records(item.get("locationRestrictions"))
    if countries is None:
        return "Remote (candidate eligibility not supplied)"
    if not countries:
        return "Remote (no candidate-country restriction)"
    return (
        "Remote (candidate must be located in: "
        + ", ".join(c["name"] or c["alpha2"] or c["slug"] for c in countries)
        + ")"
    )


def _search(term):
    found, previous = [], None
    for page in range(1, settings.source_max_pages + 1):
        params = {"q": term, "country": "EG", "page": page, "sort": "recent"}
        items = records(get_json(URL, params=params), "jobs")
        if not items or items == previous:
            break
        found.extend(items)
        previous = items
    return found


def _parse(item):
    published = first(item, "pubDate", "publishedAt", "createdAt", "datePosted")
    updated = first(item, "updatedAt", "updated_at", "modifiedAt", "updated")
    urls = [str(item.get(key) or "") for key in ("applicationLink", "applicationUrl", "url")]
    url = next((value for value in urls if ats_posting_key(value)), next((value for value in urls if value), ""))
    return normalize_job(
        source="himalayas",
        source_id=first(item, "guid", "id", "slug", "url"),
        title=first(item, "title", "jobTitle"),
        company=first(item, "companyName", "company"),
        location=_location(item),
        url=url,
        description=first(item, "description", "excerpt", "descriptionText"),
        posted_at=published or updated,
        date_kind="posted" if published else "updated" if updated else "unknown",
        remote=True,
        employment_type=first(item, "employmentType", "employment_type"),
        eligibility=_eligibility_metadata(item),
        description_quality="full" if first(item, "description", "descriptionText") else "summary",
    )


def fetch_jobs():
    jobs, successes = [], 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for future in as_completed([pool.submit(_search, term) for term in SEARCHES]):
            try:
                jobs.extend(job for item in future.result() if (job := _parse(item)))
                successes += 1
            except (httpx.HTTPError, ValueError, RuntimeError):
                LOG.warning("A Himalayas search failed")
    if not successes:
        raise RuntimeError("All Himalayas searches failed")
    return unique_jobs(jobs)
