"""Posting date parsing and freshness checks."""

from datetime import datetime, timedelta, timezone
from app.config import settings


def parse_date(value: str) -> datetime:
    raw = str(value).strip()
    if raw.isdigit():
        number = int(raw)
        return datetime.fromtimestamp(number / 1000 if number > 10_000_000_000 else number, timezone.utc)
    date = datetime.fromisoformat(raw.replace("Z", "+00:00").replace("z", "+00:00"))
    return date.replace(tzinfo=timezone.utc) if date.tzinfo is None else date.astimezone(timezone.utc)


def posting_age(value: str) -> tuple[bool, str]:
    if not value:
        return False, "Posting date missing; cannot verify freshness"
    try:
        age = datetime.now(timezone.utc) - parse_date(value)
    except (ValueError, TypeError, OSError, OverflowError):
        return False, "Posting date could not be parsed"
    if age < timedelta(days=-1):
        return False, "Posting date unexpectedly in the future"
    if age > timedelta(days=settings.max_posting_age_days):
        return False, f"Older than {settings.max_posting_age_days} days ({age.days} days)"
    return True, f"Date is within {settings.max_posting_age_days} days ({max(0, age.days)} days ago)"
