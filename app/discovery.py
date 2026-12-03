"""Search sources concurrently, qualify results, and deliver manual job alerts."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from time import monotonic
import httpx
from app.config import settings
from app.matching import classify
from app.matching.dates import posting_age
from app.sources import enabled_sources
from app import storage, telegram

QUALITY = {"full": 3, "summary": 2, "metadata": 1, "unknown": 0}
LOG = logging.getLogger(__name__)


def _completeness(job):
    return (
        QUALITY.get(job.description_quality, 0),
        min(len(job.description), 5000),
        job.date_kind == "posted",
        bool(job.eligibility),
    )


def deduplicate_jobs(jobs):
    unique = {}
    for job in jobs:
        key = storage.identity(job.url)
        if key and (key not in unique or _completeness(job) > _completeness(unique[key])):
            unique[key] = job
    return list(unique.values())


def _fetch_source(name, fetch):
    started = monotonic()
    try:
        return fetch()
    finally:
        LOG.info("source_finished source=%s elapsed_seconds=%.3f", name, monotonic() - started)


def _source_error(name, exc):
    error = {"source": name, "error": type(exc).__name__}
    if isinstance(exc, httpx.HTTPStatusError):
        error["http_status"] = exc.response.status_code
    LOG.warning(
        "source_failed source=%s error=%s http_status=%s", name, error["error"], error.get("http_status", "none")
    )
    return error


def fetch_all(sources=None):
    jobs, counts, errors = [], {}, []
    with ThreadPoolExecutor(max_workers=settings.source_workers) as pool:
        selected = enabled_sources() if sources is None else sources
        futures = {pool.submit(_fetch_source, name, fetch): name for name, fetch in selected}
        for future in as_completed(futures):
            name = futures[future]
            try:
                result = future.result()
                counts[name] = len(result)
                jobs.extend(result)
                LOG.info("source_complete source=%s jobs=%d", name, counts[name])
            except Exception as exc:
                counts[name] = 0
                errors.append(_source_error(name, exc))
    return deduplicate_jobs(jobs), counts, sorted(errors, key=lambda item: item["source"])


def _alertable(status, value):
    return (
        status == "match"
        or status == "review"
        and settings.notify_review_candidates
        and value >= settings.review_min_score
    )


def _pending_eligible(row):
    if not posting_age(row["posted_at"])[0]:
        return False
    status, value, _, _ = classify(storage.row_job(row))
    return _alertable(status, value)


def _deliver_pending():
    sent, seen, failures = 0, set(), 0
    for row in storage.pending_jobs(limit=settings.max_alerts_per_run, eligible=_pending_eligible):
        job = storage.row_job(row)
        status, value, reasons, concerns = classify(job)
        key = storage.identity(job.url)
        if key in seen or not _alertable(status, value):
            continue
        if not telegram.send_message(telegram.format_message(job, status, value, reasons, concerns), url=job.url):
            failures += 1
            break
        storage.mark_notified(row["id"], job.url)
        seen.add(key)
        sent += 1
        if sent >= settings.max_alerts_per_run:
            break
    return sent, failures


def _report(jobs, counts, errors, decisions):
    statuses = Counter(decision[0] for decision in decisions)
    return {
        "fetched": sum(counts.values()),
        "unique_jobs": len(jobs),
        "source_counts": dict(sorted(counts.items())),
        "source_errors": errors,
        "classifications": dict(statuses),
        "telegram_messages_sent": 0,
        "delivery_failures": 0,
    }


def _preview(jobs, decisions):
    return [
        {
            "title": job.title,
            "company": job.company,
            "url": job.url,
            "status": status,
            "score": value,
            "reasons": reasons,
            "concerns": concerns,
        }
        for job, (status, value, reasons, concerns) in zip(jobs, decisions)
        if _alertable(status, value)
    ][: settings.max_alerts_per_run]


def run_once(*, dry_run=False):
    if not dry_run and not telegram.configured():
        raise ValueError("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID, or use --dry-run")
    jobs, counts, errors = fetch_all()
    decisions = [classify(job) for job in jobs]
    report = _report(jobs, counts, errors, decisions)
    if dry_run:
        return {**report, "dry_run": True, "preview": _preview(jobs, decisions)}
    storage.init_db()
    report["newly_stored"] = sum(storage.upsert_job(job, *decision)[1] for job, decision in zip(jobs, decisions))
    report["telegram_messages_sent"], report["delivery_failures"] = _deliver_pending()
    return report
