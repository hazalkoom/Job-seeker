"""Independent RSS/Atom job feeds with explicit publication evidence."""

import logging
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlparse
from app.config import settings
from app.matching.dates import parse_date
from app.sources.common import clean_html, get_text, normalize_job

LOG = logging.getLogger(__name__)
WORLDWIDE_REMOTE = re.compile(
    r"\bremote[-–—,: ]+(?:worldwide|anywhere|globally)\b|\bworldwide remote\b|\bwork from anywhere\b"
)
EGYPT_REMOTE = re.compile(r"\bremote[-–—,: ]+(?:(?:from|in) )?egypt\b|\bwork from egypt\b|\begypt-based remote\b")


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].casefold()


def _child_text(element, *names):
    return next(
        (
            (child.text or "").strip()
            for child in element.iter()
            if child is not element and _local_name(child.tag) in names and (child.text or "").strip()
        ),
        "",
    )


def _link(element):
    links = [
        (child.attrib.get("rel", "").casefold(), child.attrib.get("href", "").strip() or (child.text or "").strip())
        for child in element.iter()
        if _local_name(child.tag) == "link"
    ]
    return next(
        (url for rel, url in links if url and rel in {"", "alternate"}), next((url for _, url in links if url), "")
    )


def _date_value(element):
    for name in ("pubdate", "published", "date", "updated", "lastbuilddate"):
        value = _child_text(element, name)
        if value:
            return value, "updated" if name in {"updated", "lastbuilddate"} else "posted"
    return "", "unknown"


def _date(value):
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).isoformat()
    except (TypeError, ValueError):
        try:
            return parse_date(value).isoformat()
        except (TypeError, ValueError, OverflowError):
            return ""


def _infer_company_from_title(title):
    match = re.search(r"\bat\s+([^|]{2,100}?)\s*$", title, re.I)
    candidate = match[1].strip(" -–—|,:;") if match else ""
    return (
        candidate if candidate.casefold() not in {"", "home", "remote", "company", "us", "work"} else "Unknown company"
    )


def _rss_company(item, title, feed_name):
    for name in ("author", "creator", "company", "companyname", "organization", "source"):
        candidate = _child_text(item, name)
        if candidate and candidate.strip().casefold() != feed_name.strip().casefold():
            return candidate
    return _infer_company_from_title(title)


def _is_remote_feed(name, url):
    parsed = urlparse(url)
    return (
        (parsed.hostname or "").endswith("weworkremotely.com")
        or "remote" in name.casefold()
        or "/remote-" in parsed.path
        or "remote" in parse_qs(parsed.query).get("workplace", [])
    )


def _location(text, remote_feed):
    text = " ".join(text.casefold().split())
    if WORLDWIDE_REMOTE.search(text):
        return "Remote worldwide", "Remote worldwide", True
    if EGYPT_REMOTE.search(text):
        return "Remote Egypt", "Remote Egypt", True
    if remote_feed or re.search(r"\b(remote|work from home|distributed)\b", text):
        return "Remote (eligibility not supplied)", "", True
    city = re.search(r"\b(cairo|mansoura|giza|egypt|germany|poland|netherlands|france|greece)\b", text)
    return city[0].title() if city else "Location not supplied", "", False


def _parse(item, name, remote_feed):
    title, url = _child_text(item, "title"), _link(item)
    description = _child_text(item, "description", "summary", "content", "encoded")
    location, eligibility, remote = _location(f"{title} {clean_html(description)}", remote_feed)
    date, kind = _date_value(item)
    return normalize_job(
        source=f"rss:{name.casefold().replace(' ', '_')}",
        source_id=url,
        title=title,
        company=_rss_company(item, title, name),
        location=location,
        url=url,
        description=description,
        posted_at=_date(date),
        date_kind=kind,
        remote=remote,
        eligibility=eligibility,
        description_quality="summary",
    )


def fetch_jobs():
    jobs, successes = [], 0
    for name, url in settings.rss_feeds:
        try:
            root = ET.fromstring(get_text(url))
            jobs.extend(
                job
                for item in root.iter()
                if _local_name(item.tag) in {"item", "entry"}
                and (job := _parse(item, name, _is_remote_feed(name, url)))
            )
            successes += 1
        except Exception as exc:
            LOG.warning("RSS feed %s failed (%s)", name, type(exc).__name__)
    if settings.rss_feeds and not successes:
        raise RuntimeError("All configured RSS feeds failed")
    return jobs
