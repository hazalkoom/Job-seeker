"""Targeted public Remotive searches with bounded concurrency."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
from app.sources.common import get_json, map_jobs, normalize_job, records, unique_jobs

URL = "https://remotive.com/api/remote-jobs"
SEARCHES = (
    "node.js",
    "django",
    "fastapi",
    "angular",
    "react",
    "backend developer",
    "full stack developer",
    "junior developer",
    "python developer",
    "internship",
    "graduate",
    "QA automation",
)
LOG = logging.getLogger(__name__)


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


def _search(term):
    return map_jobs(records(get_json(URL, params={"search": term}), "jobs"), _parse)


def fetch_jobs():
    jobs, successes = [], 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for future in as_completed([pool.submit(_search, term) for term in SEARCHES]):
            try:
                jobs.extend(future.result())
                successes += 1
            except (httpx.HTTPError, ValueError):
                LOG.warning("A Remotive search failed")
    if not successes:
        raise RuntimeError("All Remotive searches failed")
    return unique_jobs(jobs)
