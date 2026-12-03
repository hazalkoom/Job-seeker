"""Canonical listing identity shared by collection and delivery history."""

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source"}
ATS_PATTERNS = {
    "boards.greenhouse.io": ("greenhouse", r"([\w.-]+)/jobs/(\d+)"),
    "job-boards.greenhouse.io": ("greenhouse", r"([\w.-]+)/jobs/(\d+)"),
    "jobs.lever.co": ("lever", r"([\w.-]+)/([\w-]+)(?:/apply)?"),
    "jobs.eu.lever.co": ("lever", r"([\w.-]+)/([\w-]+)(?:/apply)?"),
    "jobs.ashbyhq.com": ("ashby", r"([\w.-]+)/([\w-]+)(?:/application)?"),
    "apply.workable.com": ("workable", r"([\w.-]+)/j/([\w-]+)(?:/apply)?"),
    "jobs.smartrecruiters.com": ("smartrecruiters", r"([\w.-]+)/(\d+)(?:-[^/]+)?"),
}


def _clean_query(parsed):
    return [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING
    ]


def canonical_job_url(value):
    raw = str(value or "").strip()
    try:
        parsed = urlsplit(raw)
        if parsed.scheme.casefold() not in {"http", "https"} or not parsed.netloc:
            return raw.casefold()
        parts = (
            parsed.scheme.casefold(),
            parsed.netloc.casefold(),
            parsed.path.rstrip("/"),
            urlencode(_clean_query(parsed), doseq=True),
            "",
        )
        return urlunsplit(parts)
    except ValueError:
        return raw.casefold()


def ats_posting_key(url):
    try:
        parsed = urlsplit(canonical_job_url(url))
    except ValueError:
        return ""
    provider, pattern = ATS_PATTERNS.get(parsed.hostname or "", ("", ""))
    match = re.fullmatch(pattern, parsed.path.strip("/"), re.I) if pattern else None
    if not match:
        return ""
    board, posting = match.groups()
    return f"{provider}:{board.casefold()}:{posting.casefold()}"
