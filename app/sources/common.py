"""Shared GET-only transport, source isolation, and job normalization."""

from __future__ import annotations
import logging
import re
import time
from datetime import datetime, timezone
import httpx
from app.config import settings
from app.models import Job
from app.text import clean_html

LOG = logging.getLogger(__name__)
HEADERS = {
    "User-Agent": "PersonalJobHunter/5.0 (+public job discovery)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}


def get_response(url, *, params=None):
    for attempt in range(3):
        response = httpx.get(
            url, params=params, timeout=settings.request_timeout_seconds, headers=HEADERS, follow_redirects=True
        )
        if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
            response.raise_for_status()
            return response
        time.sleep(min(10, 2**attempt))
    raise RuntimeError("HTTP retry budget exhausted")


def get_json(url, *, params=None):
    return get_response(url, params=params).json()


def get_text(url):
    return get_response(url).text


def first(item, *keys, default=""):
    return next((item[key] for key in keys if item.get(key) not in (None, "", [], {})), default)


def iso_date(value):
    if value in (None, ""):
        return ""
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000 if value > 10_000_000_000 else value, timezone.utc).isoformat()
        except (ValueError, OSError, OverflowError):
            return ""
    return str(value).strip()


def is_http_url(value):
    return str(value or "").startswith(("https://", "http://"))


def workplace(location, remote=False, explicit=""):
    text = f"{location} {explicit}".casefold()
    if remote or re.search(r"\b(remote|work from home|distributed|anywhere)\b", text):
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    return "onsite" if re.search(r"on[- ]?site|in[- ]office|office based|in person", text) else "unknown"


def _details(data, location):
    data["description"] = clean_html(data.get("description"))
    data["posted_at"] = iso_date(data.get("posted_at"))
    data["date_kind"] = data.get("date_kind", "posted") if data["posted_at"] else "unknown"
    quality = data.get("description_quality", "unknown")
    data["description_quality"] = quality if quality in {"full", "summary", "metadata", "unknown"} else "unknown"
    if not data["description"]:
        data["description_quality"] = "unknown"
    data["workplace_type"] = workplace(location, data.get("remote", False), data.get("workplace_type", ""))
    for key in ("employment_type", "eligibility"):
        data[key] = clean_html(data.get(key))
    return data


def normalize_job(*, source, source_id, title, company, location, url, **data):
    title, url = clean_html(title), str(url or "").strip()
    if not title or not is_http_url(url):
        return None
    location = clean_html(location) or (
        "Remote (eligibility not supplied)" if data.get("remote") else "Location not supplied"
    )
    return Job(
        source=source,
        source_id=str(source_id or url),
        title=title,
        company=clean_html(company) or "Unknown company",
        location=location,
        url=url,
        **_details(data, location),
    )


def records(data, key=None):
    items = data.get(key, []) if isinstance(data, dict) and key else data
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def map_jobs(items, parser, *args):
    jobs = []
    for item in items:
        try:
            job = parser(item, *args)
            if job:
                jobs.append(job)
        except (TypeError, ValueError, KeyError):
            LOG.warning("Ignored malformed %s record", parser.__module__)
    return jobs


def collect_boards(boards, reader):
    jobs, successes = [], 0
    for company, slug in boards:
        try:
            jobs.extend(reader(company, slug))
            successes += 1
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            LOG.warning("Board %s failed for %s", slug, reader.__module__)
    if boards and not successes:
        raise RuntimeError("All configured boards failed")
    return jobs


def unique_jobs(jobs):
    return list({(job.source, job.source_id): job for job in jobs}.values())


def required_records(data, key=None):
    items = data.get(key) if isinstance(data, dict) and key else data if key is None else None
    if not isinstance(items, list):
        raise ValueError("Source response must contain a record list")
    return [item for item in items if isinstance(item, dict)]
