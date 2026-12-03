"""Independent RSS/Atom job feeds with explicit publication evidence."""

import logging
import re
from urllib.parse import parse_qs, urlparse
from app.config import settings
from app.sources.feed_xml import child_text, entry_link, entry_date, parse_feed_date, feed_items
from app.sources.common import clean_html, get_text, normalize_job

LOG = logging.getLogger(__name__)
WORLDWIDE_REMOTE = re.compile(
    r"\bremote[-–—,: ]+(?:worldwide|anywhere|globally)\b|\bworldwide remote\b|\bwork from anywhere\b"
)
EGYPT_REMOTE = re.compile(r"\bremote[-–—,: ]+(?:(?:from|in) )?egypt\b|\bwork from egypt\b|\begypt-based remote\b")


def _infer_company_from_title(title):
    match = re.search(r"\bat\s+([^|]{2,100}?)\s*$", title, re.I)
    candidate = match[1].strip(" -–—|,:;") if match else ""
    return (
        candidate if candidate.casefold() not in {"", "home", "remote", "company", "us", "work"} else "Unknown company"
    )


def _rss_company(item, title, feed_name):
    for name in ("author", "creator", "company", "companyname", "organization", "source"):
        candidate = child_text(item, name)
        if candidate and candidate.strip().casefold() != feed_name.strip().casefold():
            return candidate
    return _infer_company_from_title(title)


def _is_remote_feed(name, url):
    parsed = urlparse(url)
    return (
        (parsed.hostname or "").removeprefix("www.") in {"weworkremotely.com", "realworkfromanywhere.com"}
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


def _item_location(item, title, description, remote_feed):
    explicit = child_text(item, "region", "location", "joblocation")
    if explicit:
        if re.fullmatch(r"anywhere(?: in the world)?|worldwide|global", explicit, re.I):
            explicit = "Remote worldwide"
        remote = remote_feed or "remote" in explicit.casefold()
        return explicit, explicit, remote
    return _location(f"{title} {clean_html(description)}", remote_feed)


def _parse(item, name, remote_feed):
    title, url = child_text(item, "title"), entry_link(item)
    description = child_text(item, "description", "summary", "content", "encoded")
    location, eligibility, remote = _item_location(item, title, description, remote_feed)
    date, kind = entry_date(item)
    return normalize_job(
        source=f"rss:{name.casefold().replace(' ', '_')}",
        source_id=url,
        title=title,
        company=_rss_company(item, title, name),
        location=location,
        url=url,
        description=description,
        posted_at=parse_feed_date(date),
        date_kind=kind,
        remote=remote,
        eligibility=eligibility,
        description_quality="summary",
    )


def fetch_jobs():
    jobs, successes = [], 0
    for name, url in settings.rss_feeds:
        try:
            jobs.extend(
                job for item in feed_items(get_text(url)) if (job := _parse(item, name, _is_remote_feed(name, url)))
            )
            successes += 1
        except Exception as exc:
            LOG.warning("RSS feed %s failed (%s)", name, type(exc).__name__)
    if settings.rss_feeds and not successes:
        raise RuntimeError("All configured RSS feeds failed")
    return jobs
