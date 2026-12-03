"""Shared public RSS/Atom entry, link and date parsing; no HTTP or policy."""

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from app.matching.dates import parse_date


def local_name(tag):
    return tag.rsplit("}", 1)[-1].casefold()


def child_text(element, *names):
    return next(
        (
            (child.text or "").strip()
            for child in element.iter()
            if child is not element and local_name(child.tag) in names and (child.text or "").strip()
        ),
        "",
    )


def entry_link(element):
    links = [
        (child.attrib.get("rel", "").casefold(), child.attrib.get("href", "").strip() or (child.text or "").strip())
        for child in element.iter()
        if local_name(child.tag) == "link"
    ]
    return next(
        (url for rel, url in links if url and rel in {"", "alternate"}), next((url for _, url in links if url), "")
    )


def entry_date(element):
    for name in ("pubdate", "published", "date", "updated", "lastbuilddate"):
        value = child_text(element, name)
        if value:
            return value, "updated" if name in {"updated", "lastbuilddate"} else "posted"
    return "", "unknown"


def parse_feed_date(value):
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).isoformat()
    except (TypeError, ValueError):
        try:
            return parse_date(value).isoformat()
        except (TypeError, ValueError, OverflowError):
            return ""


def feed_items(text: str) -> list[ET.Element]:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("Invalid public job-feed XML") from exc
    if local_name(root.tag) not in {"rss", "feed", "rdf"}:
        raise ValueError("Expected an RSS or Atom feed")
    return [item for item in root.iter() if local_name(item.tag) in {"item", "entry"}]
