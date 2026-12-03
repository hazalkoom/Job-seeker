"""Curated European opportunities; first-seen dates stay explicitly unverified."""

import logging
import re
from app.config import settings
from app.sources.common import first, get_json, map_jobs, normalize_job, records, unique_jobs

URL = "https://techopportunities.eu/api/v1/opportunities"
PAGE_SIZE = 100
CATEGORIES = ("software-engineering", "machine-learning")
LOG = logging.getLogger(__name__)


def _first_seen_window(days):
    return "24-hours" if days <= 1 else "7-days" if days <= 7 else "30-days" if days <= 30 else ""


def _parameters(category, page):
    params = {"category": category, "sort": "first-seen-desc", "page-size": PAGE_SIZE, "page": page}
    recency = _first_seen_window(settings.max_posting_age_days)
    return {**params, **({"first-seen": recency} if recency else {})}


def _last_page(data, count, page):
    try:
        total = int((data.get("pagination") or {}).get("totalPages", 0) or 0)
    except (TypeError, ValueError):
        total = 0
    return count < PAGE_SIZE or bool(total and page >= total)


def _fetch_category(category, max_pages):
    found = []
    for page in range(1, max_pages + 1):
        try:
            data = get_json(URL, params=_parameters(category, page))
            items = records(data, "data")
        except Exception:
            LOG.warning("European Tech Opportunities category %s page %s failed", category, page)
            break
        found.extend(items)
        if _last_page(data, len(items), page):
            break
    return found


def _safe_location(location, remote):
    if remote and re.search(r"worldwide|anywhere|globally|global", location, re.I):
        return "Remote (eligibility not supplied)"
    return location


def _metadata(item):
    metadata = [f"Category: {item.get('category', 'software-engineering')}"]
    metadata.extend(
        f"{label}: {item[key]}"
        for key, label in (("industries", "Industries"), ("startDate", "Expected start"))
        if item.get(key)
    )
    return ". ".join(metadata)


def _remote(item):
    return bool(
        re.search(
            r"remote|work from home|distributed|telecommute|anywhere",
            f"{item.get('title')} {item.get('location')}",
            re.I,
        )
    )


def _parse(item):
    remote = _remote(item)
    return normalize_job(
        source="european_tech_opportunities",
        source_id=first(item, "linkedinJobId", "linkedin_job_id", "link"),
        title=item.get("title"),
        company=item.get("company"),
        location=_safe_location(str(item.get("location") or ""), remote),
        url=item.get("link"),
        description=_metadata(item),
        posted_at=item.get("firstSeenAt"),
        date_kind="unknown",
        remote=remote,
        employment_type=first(item, "employmentType", "employment_type"),
        eligibility="",
        description_quality="metadata",
    )


def fetch_jobs():
    pages = settings.european_tech_opportunities_max_pages
    return unique_jobs(job for category in CATEGORIES for job in map_jobs(_fetch_category(category, pages), _parse))
