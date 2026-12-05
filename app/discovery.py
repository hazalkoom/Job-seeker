"""Search sources concurrently, qualify results, and deliver manual job alerts."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from time import monotonic
import httpx
from app.config import settings
from app.matching import classify
from app.matching.priority import candidate_rank, candidate_tier, select_candidates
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


def _pending_rank(row):
    job = storage.row_job(row)
    return candidate_rank(job, classify(job))


def _assess_pending(row):
    job = storage.row_job(row)
    return job, classify(job)


def _deliver_pending():
    rows = storage.pending_jobs(limit=settings.max_alerts_per_run, rank=_pending_rank)
    candidates = [_assess_pending(row) for row in rows]
    selected = select_candidates(candidates, settings.max_alerts_per_run, settings.max_stretch_alerts_per_run)
    row_ids = {storage.identity(row["url"]): row["id"] for row in rows}
    sent, failures = 0, 0
    for job, decision in selected:
        status, value, reasons, concerns = decision
        if not telegram.send_message(telegram.format_message(job, status, value, reasons, concerns), url=job.url):
            failures += 1
            break
        storage.mark_notified(row_ids[storage.identity(job.url)], job.url)
        sent += 1
        if sent >= settings.max_alerts_per_run:
            break
    return sent, failures, _tier_counts(selected)


def _report(jobs, counts, errors, decisions):
    statuses = Counter(decision[0] for decision in decisions)
    return {
        "fetched": sum(counts.values()),
        "unique_jobs": len(jobs),
        "source_counts": dict(sorted(counts.items())),
        "source_errors": errors,
        "classifications": {key: statuses.get(key, 0) for key in ("match", "review", "reject")},
        "candidate_counts": _tier_counts(list(zip(jobs, decisions))),
        "selected_counts": {key: 0 for key in ("core", "review", "stretch")},
        "telegram_messages_sent": 0,
        "delivery_failures": 0,
    }


def _tier_counts(candidates):
    tiers = ("core", "review", "stretch")
    return {tier: sum(candidate_tier(job, decision) == tier for job, decision in candidates) for tier in tiers}


def _preview(jobs, decisions):
    selected = select_candidates(
        list(zip(jobs, decisions)), settings.max_alerts_per_run, settings.max_stretch_alerts_per_run
    )
    preview = [
        {
            "title": job.title,
            "company": job.company,
            "url": job.url,
            "status": status,
            "score": value,
            "reasons": reasons,
            "concerns": concerns,
        }
        for job, (status, value, reasons, concerns) in selected
    ]
    return preview, _tier_counts(selected)


def run_once(*, dry_run=False):
    if not dry_run and not telegram.configured():
        raise ValueError("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID, or use --dry-run")
    jobs, counts, errors = fetch_all()
    decisions = [classify(job) for job in jobs]
    report = _report(jobs, counts, errors, decisions)
    if dry_run:
        preview, selected = _preview(jobs, decisions)
        return {**report, "dry_run": True, "preview": preview, "selected_counts": selected}
    storage.init_db()
    report["newly_stored"] = sum(storage.upsert_job(job, *decision)[1] for job, decision in zip(jobs, decisions))
    sent, failures, selected = _deliver_pending()
    report["telegram_messages_sent"], report["delivery_failures"] = sent, failures
    report["selected_counts"] = selected
    return report
