"""Public hiring-thread discovery; employer links remain manual application links."""

import html
import re
from bs4 import BeautifulSoup
from app.config import settings
from app.sources.common import clean_html, first, get_json, normalize_job, records, unique_jobs

URL = "https://hn.algolia.com/api/v1/search_by_date"


def _parts(raw):
    return [part.strip() for part in clean_html(raw.split("<p>")[0]).split("|") if part.strip()]


def _role(parts):
    return next(
        (
            part[:120]
            for part in parts[1:]
            if re.search(r"engineer|developer|backend|full.?stack|software|\bqa\b|support", part, re.I)
        ),
        "Software Engineer",
    )


def _employer_links(raw):
    return [
        str(a["href"])
        for a in BeautifulSoup(raw, "html.parser").select("a[href]")
        if str(a["href"]).startswith(("https://", "http://"))
    ]


def parse_hn_comment(comment):
    raw = html.unescape(str(first(comment, "comment_text", "text")))
    links = _employer_links(raw)
    if not links:
        return None
    parts = _parts(raw)
    location = " | ".join(parts[1:])[:240]
    return normalize_job(
        source="hn_jobs",
        source_id=f"hn:{first(comment, 'objectID', 'id', default=links[0])}",
        title=_role(parts),
        company=parts[0] if parts else "Unknown company",
        location=location,
        url=links[0],
        description=clean_html(raw),
        posted_at=comment.get("created_at"),
        remote="remote" in location.casefold(),
        eligibility=location,
        description_quality="summary",
    )


def fetch_jobs():
    stories = records(
        get_json(
            URL, params={"query": '"Ask HN: Who is hiring?"', "tags": "story,author_whoishiring", "hitsPerPage": 1}
        ),
        "hits",
    )
    if not stories or not stories[0].get("objectID"):
        return []
    jobs = []
    for page in range(settings.source_max_pages):
        items = records(
            get_json(URL, params={"tags": f"comment,story_{stories[0]['objectID']}", "hitsPerPage": 200, "page": page}),
            "hits",
        )
        jobs.extend(job for item in items if (job := parse_hn_comment(item)))
        if len(items) < 200:
            break
    return unique_jobs(jobs)
