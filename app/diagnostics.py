"""Allow-listed, network-free diagnostics for local configuration and history."""

from importlib.metadata import PackageNotFoundError, version
from platform import python_version
from app.config import settings
from app.sources import source_states
from app.storage import inspect_history

BUDGET_SETTINGS = (
    "source_workers",
    "source_max_pages",
    "request_timeout_seconds",
    "max_alerts_per_run",
    "max_stretch_alerts_per_run",
)


def _dependency_version(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def collect_diagnostics() -> dict[str, object]:
    """Report presence and health only; never return credentials, URLs or job text."""
    return {
        "python_version": python_version(),
        "dependencies": {name: _dependency_version(name) for name in ("httpx", "beautifulsoup4", "python-dotenv")},
        "sources": source_states(),
        "telegram": {
            "bot_token_present": bool(settings.telegram_bot_token),
            "chat_id_present": bool(settings.telegram_chat_id),
        },
        "budgets": {name: getattr(settings, name) for name in BUDGET_SETTINGS},
        "database": inspect_history(),
    }
