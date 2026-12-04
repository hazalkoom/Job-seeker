"""Shared bounded selection priority for previews and notification delivery."""

from app.config import settings
from app.matching import qualification as q
from app.matching.dates import parse_date
from app.matching.engine import experience_tier
from app.models import Job
from app.urls import ats_posting_key, canonical_job_url

TIERS = {"core": 0, "review": 1, "stretch": 2}
ROLES = {"fullstack": 0, "backend": 1, "frontend": 2, "software": 3}
Decision = tuple[str, int, list[str], list[str]]
Candidate = tuple[Job, Decision]
BLOCKED_CONCERNS = (
    "does not confirm that applicants in egypt",
    "eligibility not confirmed",
    "conflicting egypt eligibility",
    "conflicting country eligibility",
    "could not be parsed",
    "missing or malformed",
    "manual verification",
    "unsupported candidate-country",
    "unknown country eligibility",
    "target primary stack is unverified",
    "metadata/tags are available",
    "description completeness is unknown",
)


def candidate_identity(job: Job) -> str:
    return ats_posting_key(job.url) or canonical_job_url(job.url)


def candidate_tier(job: Job, decision: Decision) -> str:
    status, value, _reasons, concerns = decision
    if job.description_quality in {"metadata", "unknown"} or _blocked(concerns) or not _alertable(status, value):
        return ""
    experience = experience_tier(job.title, job.description)
    if experience == "stretch":
        return "stretch"
    return "core" if status == "match" and experience == "core" else "review"


def _blocked(concerns):
    return any(any(term in item.casefold() for term in BLOCKED_CONCERNS) for item in concerns)


def _alertable(status, value):
    review = status == "review" and settings.notify_review_candidates and value >= settings.review_min_score
    return status == "match" or review


def candidate_rank(job: Job, decision: Decision) -> tuple | None:
    tier = candidate_tier(job, decision)
    if not tier:
        return None
    return (
        TIERS[tier],
        *_evidence_rank(job, decision),
        -_freshness(job),
        candidate_identity(job),
        job.title.casefold(),
    )


def _evidence_rank(job, decision):
    evidence = q.primary_evidence(f"{job.title} {job.description}")
    role = q.role_family(job.title, job.description)
    return -len(evidence), len(decision[3]), ROLES.get(role, 4)


def _freshness(job):
    try:
        return parse_date(job.posted_at).timestamp()
    except (ValueError, TypeError, OSError, OverflowError):
        return 0.0


def select_candidates(candidates: list[Candidate], limit: int, stretch_limit: int) -> list[Candidate]:
    if limit <= 0:
        return []
    ordered = sorted(
        (item for item in candidates if candidate_rank(*item) is not None),
        key=lambda item: candidate_rank(*item),
    )
    return _retain_identities(ordered, limit, stretch_limit)


def _retain_identities(ordered, limit, stretch_limit):
    selected, seen, stretch = [], set(), 0
    for job, decision in ordered:
        key = candidate_identity(job)
        tier = candidate_tier(job, decision)
        if key in seen or tier == "stretch" and stretch >= stretch_limit:
            continue
        seen.add(key)
        selected.append((job, decision))
        stretch += tier == "stretch"
        if len(selected) >= limit:
            break
    return selected
