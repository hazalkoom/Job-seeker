"""Explicit source registry: add a connector and one provider declaration."""

from importlib import import_module
from app.config import settings

PROVIDERS = (
    ("greenhouse", "greenhouse_boards"),
    ("lever", "lever_sites"),
    ("ashby", "ashby_boards"),
    ("workable", "workable_accounts"),
    ("smartrecruiters", "smartrecruiters_companies"),
    ("recruitee", "recruitee_companies"),
    ("bamboohr", "bamboohr_companies"),
    ("breezy", "breezy_companies"),
    ("teamtailor", "teamtailor_companies"),
    ("pinpoint", "pinpoint_boards"),
    ("workingnomads", None),
    ("fourdayweek", None),
    ("remoteok", None),
    ("remotive", None),
    ("himalayas", None),
    ("jobicy", None),
    ("arbeitnow", None),
    ("european_tech_opportunities", None),
    ("nomado24", None),
    ("hn_jobs", None),
    ("google_jobs", "serpapi_api_key"),
    ("rss_feeds", "rss_feeds"),
    ("career_pages", "career_pages"),
)


def _source_state(name, required):
    if not getattr(settings, f"enable_{name}", True):
        return "disabled"
    return "ready" if not required or getattr(settings, required) else "unconfigured"


def source_states() -> list[dict[str, str | None]]:
    """Describe activation without importing adapters or exposing setting values."""
    return [
        {"name": name, "state": _source_state(name, required), "prerequisite": required.upper() if required else None}
        for name, required in PROVIDERS
    ]


def enabled_sources():
    return [
        (source["name"], import_module(f"app.sources.{source['name']}").fetch_jobs)
        for source in source_states()
        if source["state"] == "ready"
    ]
