"""Guard configuration contracts that affect scheduled source coverage."""

from importlib import import_module
from pathlib import Path
import re
from app.config import DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES, settings
from app.sources import PROVIDERS

NEW_SETTINGS = (
    "ENABLE_FOURDAYWEEK",
    "ENABLE_WORKINGNOMADS",
    "ENABLE_PINPOINT",
    "ENABLE_TEAMTAILOR",
    "PINPOINT_BOARDS",
    "TEAMTAILOR_COMPANIES",
    "MAX_STRETCH_ALERTS_PER_RUN",
)


def _workflow_variables():
    text = Path(".github/workflows/job-hunter.yml").read_text()
    return set(re.findall(r"^      ([A-Z][A-Z0-9_]+):", text, re.M))


def test_every_provider_flag_and_prerequisite_reaches_scheduled_runs():
    mapped = _workflow_variables()
    for name, required in PROVIDERS:
        assert hasattr(settings, f"enable_{name}"), name
        assert f"ENABLE_{name.upper()}" in mapped, name
        if required:
            assert hasattr(settings, required), required
            assert required.upper() in mapped, required


def test_new_public_settings_have_examples_and_configuration_docs():
    example = Path(".env.example").read_text()
    guide = Path("docs/CONFIGURATION.md").read_text()
    assert all(f"{name}=" in example and name in guide for name in NEW_SETTINGS)


def test_stretch_cap_and_frontend_coverage_reach_scheduled_defaults():
    assert "MAX_STRETCH_ALERTS_PER_RUN" in _workflow_variables()
    queries = " ".join(DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES).casefold()
    assert len(DEFAULT_GOOGLE_JOBS_ROTATING_QUERIES) == 8
    assert "frontend" in queries
    assert "workflow automation developer" not in queries


def test_declared_providers_have_callable_entry_points():
    for name, _required in PROVIDERS:
        assert callable(getattr(import_module(f"app.sources.{name}"), "fetch_jobs", None)), name


def test_job_discovery_schedule_runs_twice_daily_in_cairo():
    workflow = Path(".github/workflows/job-hunter.yml").read_text()
    assert 'cron: "0 6,18 * * *"' in workflow
    assert "timezone: Africa/Cairo" in workflow
    assert "vars.JOBHUNTER_SCHEDULE_ENABLED == 'true'" in workflow
