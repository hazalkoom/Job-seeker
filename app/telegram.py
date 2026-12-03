"""Telegram job cards; the only outbound write integration in the app."""

from html import escape
import logging
from math import isfinite
import time
import httpx
from app.config import settings

LOG = logging.getLogger(__name__)


def configured():
    return bool(settings.telegram_bot_token and settings.telegram_chat_id)


def _safe(value, limit):
    return escape(str(value or "")[:limit], quote=True)


SOURCE_CREDITS = {
    "nomado24": '<a href="https://www.nomado24.de">Nomado24</a>',
    "fourdayweek": '<a href="https://4dayweek.io">4dayweek.io</a>',
    "workingnomads": '<a href="https://www.workingnomads.com">Working Nomads</a>',
    "remotive": '<a href="https://remotive.com">Remotive</a>',
}


def _source_credit(source):
    return SOURCE_CREDITS.get(source, _safe(source, 100))


def format_message(job, status, score, reasons, concerns):
    label = "MATCH" if status == "match" else "REVIEW — verify the notes"
    lines = [
        f"<b>{label} · {score}/100</b>",
        f"<b>{_safe(job.title, 160)}</b>",
        f"{_safe(job.company, 100)} · {_safe(job.location, 160)}",
        f"Date: {_safe(job.posted_at or 'unknown', 40)} ({_safe(job.date_kind, 15)})",
        f"Source: {_source_credit(job.source)}",
    ]
    lines.extend(f"✓ {_safe(reason, 200)}" for reason in reasons[:2])
    lines.extend(f"⚠ {_safe(concern, 240)}" for concern in concerns[:3])
    return "\n".join(lines)


def _payload(message, url):
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": message,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }
    if url:
        payload["reply_markup"] = {"inline_keyboard": [[{"text": "Open job — apply manually", "url": url}]]}
    return payload


def _post(payload):
    endpoint = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        response = httpx.post(endpoint, json=payload, timeout=settings.request_timeout_seconds)
        data = response.json()
        return response.status_code, data if isinstance(data, dict) else {}
    except (httpx.HTTPError, ValueError):
        return 0, {}


def _retry_delay(data, attempt):
    fallback = 2**attempt
    parameters = data.get("parameters")
    retry = parameters.get("retry_after", fallback) if isinstance(parameters, dict) else fallback
    try:
        delay = float(retry)
    except (TypeError, ValueError, OverflowError):
        return fallback
    return max(0, min(60, delay)) if isfinite(delay) else fallback


def send_message(message, *, url=None):
    if not configured():
        return False
    for attempt in range(3):
        status, data = _post(_payload(message, url))
        if status == 200 and data.get("ok") is True:
            return True
        if status not in {429, 500, 502, 503, 504} or attempt == 2:
            LOG.error("Telegram delivery failed (status %s)", status)
            return False
        delay = _retry_delay(data, attempt)
        LOG.info("telegram_retry status=%s failed_attempt=%d delay_seconds=%s", status, attempt + 1, delay)
        time.sleep(delay)
    return False
