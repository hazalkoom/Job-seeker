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


def enabled_sources():
    return [
        (name, import_module(f"app.sources.{name}").fetch_jobs)
        for name, required in PROVIDERS
        if getattr(settings, f"enable_{name}", True) and (not required or getattr(settings, required))
    ]
