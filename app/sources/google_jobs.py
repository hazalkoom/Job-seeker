"""Optional Google Jobs discovery with a configurable SerpAPI request budget."""

import re
from datetime import datetime, timedelta, timezone
from app.config import settings, DEFAULT_GOOGLE_JOBS_FIXED_QUERY, DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES
from app.matching.dates import parse_date
from app.sources.common import first, get_json, map_jobs, normalize_job, records, unique_jobs

URL = "https://serpapi.com/search.json"
MINUTES = {"minute": 1, "min": 1, "hour": 60, "hr": 60, "day": 1440, "week": 10080, "month": 43200, "year": 525600}


def _relative_posted_at(value, *, now=None):
    raw = str(value or "").strip().lower()
    current = now or datetime.now(timezone.utc)
    current = current.replace(tzinfo=timezone.utc) if current.tzinfo is None else current.astimezone(timezone.utc)
    if not raw:
        return ""
    try:
        return parse_date(raw).isoformat()
    except (ValueError, TypeError):
        pass
    if raw in {"today", "just posted", "posted today", "now"}:
        return current.isoformat()
    if raw in {"yesterday", "posted yesterday"}:
        return (current - timedelta(days=1)).isoformat()
    match = re.search(r"(\d+)\s*\+?\s*(minute|min|hour|hr|day|week|month|year)s?\s+ago", raw)
    return (current - timedelta(minutes=int(match[1]) * MINUTES[match[2]])).isoformat() if match else ""


def _link_options(item, key):
    return [
        (str(row.get("title") or row.get("source") or "").casefold(), str(row.get("link") or ""))
        for row in records(item, key)
        if str(row.get("link", "")).startswith(("https://", "http://"))
    ]


def _application_url(item):
    options = _link_options(item, "apply_options")
    company = next(
        (
            url
            for label, url in options
            if any(word in label for word in ("company website", "company site", "employer", "careers page"))
        ),
        "",
    )
    related = _link_options(item, "related_links")
    return company or next((url for _, url in options + related), "") or str(first(item, "share_link", "link"))


def _query_terms(*, now=None):
    rotating = tuple(settings.google_jobs_rotating_queries) or DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES
    fixed = settings.google_jobs_fixed_query.strip() or DEFAULT_GOOGLE_JOBS_FIXED_QUERY
    current = now or datetime.now(timezone.utc)
    current = current.replace(tzinfo=timezone.utc) if current.tzinfo is None else current.astimezone(timezone.utc)
    slot = current.hour // 6
    index = (current.date().toordinal() * 3 + slot - 1) % len(rotating)
    sequence = ([fixed] if slot == 0 else []) + [
        rotating[(index + step) % len(rotating)] for step in range(len(rotating))
    ]
    return list(dict.fromkeys(sequence))[: getattr(settings, "google_jobs_queries_per_run", 1)]


def _parse(item):
    extensions = item.get("detected_extensions") or {}
    location, description = str(item.get("location") or ""), str(item.get("description") or "")
    date = _relative_posted_at(first(extensions, "posted_at", default=item.get("posted_at", "")))
    return normalize_job(
        source="google_jobs",
        source_id=first(item, "job_id", "id", default=_application_url(item)),
        title=item.get("title"),
        company=item.get("company_name"),
        location=location,
        url=_application_url(item),
        description=description,
        posted_at=date,
        date_kind="posted" if date else "unknown",
        remote=bool(extensions.get("work_from_home"))
        or bool(re.search(r"remote|work from home|distributed", location, re.I)),
        employment_type=extensions.get("schedule_type", ""),
        description_quality="summary",
    )


def _search(query):
    params = {"engine": "google_jobs", "q": query, "hl": "en", "api_key": settings.serpapi_api_key}
    if re.search(r"\b(egypt|cairo|mansoura|giza)\b", query, re.I):
        params.update(location="Egypt", gl="eg")
    payload = get_json(URL, params=params)
    if not isinstance(payload, dict) or payload.get("error"):
        raise ValueError("Google Jobs search failed; check API account and request budget")
    return map_jobs(records(payload, "jobs_results"), _parse)


def fetch_jobs():
    if not settings.serpapi_api_key:
        return []
    jobs, successes = [], 0
    for query in _query_terms():
        try:
            jobs.extend(_search(query))
            successes += 1
        except Exception:
            continue
    if not successes:
        raise RuntimeError("All Google Jobs searches failed")
    return unique_jobs(jobs)
