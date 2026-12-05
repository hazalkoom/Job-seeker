"""Environment and public source registries for the discovery service."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(os.getenv("JOBHUNTER_ENV_FILE", str(ROOT / ".env")), override=False)
DEFAULT_GOOGLE_JOBS_FIXED_QUERY = "junior backend OR junior full stack developer Egypt"
DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES = (
    "junior Python developer Egypt",
    "junior Node.js developer Egypt",
    "junior Angular developer Egypt",
    "graduate software engineer Egypt",
    "junior backend developer remote worldwide",
    "junior Python developer remote EMEA",
    "junior full stack developer remote worldwide",
    "junior frontend developer Egypt",
)
DEFAULT_RSS = (
    ("Python.org Jobs", "https://www.python.org/jobs/feed/rss/"),
    ("Real Work From Anywhere", "https://www.realworkfromanywhere.com/rss.xml"),
    ("We Work Remotely Backend", "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss"),
    ("We Work Remotely Full Stack", "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss"),
    ("Startup Jobs", "https://startup.jobs/feeds/jobs?role=engineering&workplace=remote"),
)


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _integer(name: str, default: int, minimum: int = 1, maximum: int = 1000) -> int:
    return max(minimum, min(maximum, int(os.getenv(name, str(default)))))


def _queries(name: str, defaults: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(x.strip() for x in os.getenv(name, "").split(";") if x.strip()) or defaults


def _named_urls(name: str, defaults=()) -> tuple[tuple[str, str], ...]:
    pairs = [item.split("|", 1) for item in os.getenv(name, "").split(";") if "|" in item]
    return tuple(
        (label.strip(), url.strip()) for label, url in pairs if url.strip().startswith(("https://", "http://"))
    ) or tuple(defaults)


def _load_ats_registry(ats: str) -> list[tuple[str, str]]:
    path = ROOT / "data" / "ats_companies.csv"
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return [
            (r["company"].strip(), r["slug"].strip())
            for r in csv.DictReader(stream)
            if r.get("ats", "").strip().casefold() == ats and r.get("company") and r.get("slug")
        ]


def _boards(variable: str, provider: str) -> tuple[tuple[str, str], ...]:
    pairs = [item.split(":", 1) for item in os.getenv(variable, "").split(";") if ":" in item]
    combined = [(name.strip(), slug.strip()) for name, slug in pairs] + _load_ats_registry(provider)
    return tuple({slug.casefold(): (name, slug) for name, slug in reversed(combined) if name and slug}.values())


@dataclass(frozen=True, slots=True)
class Settings:
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    min_match_score: int = _integer("MIN_MATCH_SCORE", 70, 0, 100)
    max_posting_age_days: int = _integer("MAX_POSTING_AGE_DAYS", 7)
    max_required_experience_years: float = max(0, float(os.getenv("MAX_REQUIRED_EXPERIENCE_YEARS", "2")))
    require_full_description_for_match: bool = _bool("REQUIRE_FULL_DESCRIPTION_FOR_MATCH", True)
    notify_review_candidates: bool = _bool("NOTIFY_REVIEW_CANDIDATES", True)
    review_min_score: int = _integer("REVIEW_MIN_SCORE", 60, 0, 100)
    max_alerts_per_run: int = _integer("MAX_ALERTS_PER_RUN", 30, 1, 100)
    max_stretch_alerts_per_run: int = _integer("MAX_STRETCH_ALERTS_PER_RUN", 5, 0, 5)
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "18"))
    source_workers: int = _integer("SOURCE_WORKERS", 4, 1, 8)
    source_max_pages: int = _integer("SOURCE_MAX_PAGES", 3, 1, 10)
    career_page_depth: int = _integer("CAREER_PAGE_DEPTH", 2, 0, 4)
    career_page_limit: int = _integer("CAREER_PAGE_LIMIT", 20, 1, 100)
    career_page_delay: float = max(0, float(os.getenv("CAREER_PAGE_DELAY_SECONDS", "1")))
    allow_regional_emea: bool = _bool("ALLOW_REGIONAL_EMEA", True)
    enable_arbeitnow: bool = _bool("ENABLE_ARBEITNOW", True)
    enable_workingnomads: bool = _bool("ENABLE_WORKINGNOMADS", True)
    enable_fourdayweek: bool = _bool("ENABLE_FOURDAYWEEK", True)
    enable_remoteok: bool = _bool("ENABLE_REMOTEOK", True)
    enable_remotive: bool = _bool("ENABLE_REMOTIVE", True)
    enable_himalayas: bool = _bool("ENABLE_HIMALAYAS", True)
    enable_jobicy: bool = _bool("ENABLE_JOBICY", True)
    enable_european_tech_opportunities: bool = _bool("ENABLE_EUROPEAN_TECH_OPPORTUNITIES", True)
    enable_nomado24: bool = _bool("ENABLE_NOMADO24", True)
    european_tech_opportunities_max_pages: int = _integer("EUROPEAN_TECH_OPPORTUNITIES_MAX_PAGES", 3, 1, 10)
    nomado24_max_pages: int = _integer("NOMADO24_MAX_PAGES", 2, 1, 5)
    nomado24_language: str = os.getenv("NOMADO24_LANGUAGE", "en").strip()
    nomado24_search_terms: tuple[str, ...] = _queries(
        "NOMADO24_SEARCH_TERMS", ("junior", "entry level", "graduate", "internship", "junior backend", "junior python")
    )
    enable_google_jobs: bool = _bool("ENABLE_GOOGLE_JOBS", True)
    serpapi_api_key: str = os.getenv("SERPAPI_API_KEY", "").strip()
    google_jobs_queries_per_run: int = _integer("GOOGLE_JOBS_QUERIES_PER_RUN", 1, 1, 10)
    google_jobs_fixed_query: str = os.getenv("GOOGLE_JOBS_FIXED_QUERY", DEFAULT_GOOGLE_JOBS_FIXED_QUERY)
    google_jobs_rotating_queries: tuple[str, ...] = _queries(
        "GOOGLE_JOBS_ROTATING_QUERIES", DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES
    )
    enable_greenhouse: bool = _bool("ENABLE_GREENHOUSE", True)
    enable_lever: bool = _bool("ENABLE_LEVER", True)
    enable_ashby: bool = _bool("ENABLE_ASHBY", True)
    enable_workable: bool = _bool("ENABLE_WORKABLE", True)
    enable_smartrecruiters: bool = _bool("ENABLE_SMARTRECRUITERS", True)
    enable_recruitee: bool = _bool("ENABLE_RECRUITEE", True)
    enable_bamboohr: bool = _bool("ENABLE_BAMBOOHR", True)
    enable_pinpoint: bool = _bool("ENABLE_PINPOINT", True)
    enable_teamtailor: bool = _bool("ENABLE_TEAMTAILOR", True)
    enable_breezy: bool = _bool("ENABLE_BREEZY", True)
    enable_hn_jobs: bool = _bool("ENABLE_HN_JOBS", True)
    enable_career_pages: bool = _bool("ENABLE_CAREER_PAGES", True)
    enable_rss_feeds: bool = _bool("ENABLE_RSS_FEEDS", True)
    greenhouse_boards: tuple = _boards("GREENHOUSE_BOARDS", "greenhouse")
    lever_sites: tuple = _boards("LEVER_SITES", "lever")
    ashby_boards: tuple = _boards("ASHBY_BOARDS", "ashby")
    workable_accounts: tuple = _boards("WORKABLE_ACCOUNTS", "workable")
    smartrecruiters_companies: tuple = _boards("SMARTRECRUITERS_COMPANIES", "smartrecruiters")
    recruitee_companies: tuple = _boards("RECRUITEE_COMPANIES", "recruitee")
    bamboohr_companies: tuple = _boards("BAMBOOHR_COMPANIES", "bamboohr")
    pinpoint_boards: tuple = _boards("PINPOINT_BOARDS", "pinpoint")
    teamtailor_companies: tuple = _boards("TEAMTAILOR_COMPANIES", "teamtailor")
    breezy_companies: tuple = _boards("BREEZY_COMPANIES", "breezy")
    career_pages: tuple = _named_urls("CAREER_PAGES")
    rss_feeds: tuple = _named_urls("RSS_FEEDS", DEFAULT_RSS)
    database_path: str = os.getenv("DATABASE_PATH", str(ROOT / "jobs.sqlite3"))


settings = Settings()
