"""Explainable match/review/reject decisions built from small independent checks."""

from dataclasses import dataclass, field
import re
from app.config import settings
from app.models import Job
from app.text import clean_html
from app.matching import rules as r
from app.matching.dates import posting_age
from app.matching.eligibility import assess_location, explicit_restriction, is_local
from app.matching.experience import assess_experience
from app.matching.scoring import has, score

SOFT = [r"\bnot required\b", r"\bnot mandatory\b", r"\bpreferred\b", r"\boptional\b", r"\bnice to have\b", r"\bbonus\b"]
SPRING = [
    r"(?:must|required|mandatory|essential).{0,100}spring\s*boot",
    r"spring\s*boot.{0,100}(?:required|mandatory|essential|must have)",
]


@dataclass
class Evidence:
    job: Job
    description: str
    body: str
    skills: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)


def _required(patterns, body):
    return any(has(patterns, sentence) and not has(SOFT, sentence) for sentence in re.split(r"(?<=[.!?;\n])\s+", body))


def _title_errors(evidence):
    title = evidence.job.title.casefold()
    if not evidence.job.url.startswith(("https://", "http://")):
        return ["Missing valid application URL"]
    if has(r.EXCLUDED_TITLE, title):
        return ["Title focuses on an excluded primary stack"] + (
            ["Existing Spring Boot experience appears mandatory"] if _required(SPRING, evidence.body) else []
        )
    if has(r.NON_ENGLISH_TITLE, title) or has(r.NON_ENGLISH_BODY, evidence.body):
        return ["Role requires non-English language fluency (e.g. French/German)"]
    if has(r.SENIOR_TITLE, title):
        return ["Senior/lead/manager/architect title"]
    if has(r.IRRELEVANT_TITLE, title) or not has(r.TARGET_ROLE, title):
        return ["Title is outside the target developer roles"]
    return []


def is_relevant_title(title):
    excluded = r.EXCLUDED_TITLE + r.NON_ENGLISH_TITLE + r.SENIOR_TITLE + r.IRRELEVANT_TITLE
    return bool(title) and has(r.TARGET_ROLE, title) and not has(excluded, title)


def _title_skills(evidence):
    alternatives = (
        (r.AI_TARGET_ROLE, "AI workflow / automation development"),
        (r.QA_TARGET_ROLE, "QA / Testing"),
        (r.SUPPORT_TARGET_ROLE, "Application & IT Support"),
    )
    for patterns, label in alternatives:
        if has(patterns, evidence.job.title):
            return [label]
    if evidence.job.description_quality != "full":
        evidence.concerns.append("Target technology is unverified; review the full employer description")
        return ["Software development (title; stack unverified)"]
    return []


def _skills(evidence):
    catalog = {**r.SKILLS, **r.AI_APPLICATION_SKILLS}
    found = [name for name, patterns in catalog.items() if has(patterns, evidence.body)]
    return found or _title_skills(evidence)


def _work_errors(evidence):
    if _required(SPRING, evidence.body):
        return ["Existing Spring Boot experience appears mandatory"]
    if _required(r.US_WORK_RESTRICTIONS, evidence.body):
        return ["Job requires US work authorization, US residency, or US citizenship"]
    restriction = explicit_restriction(evidence.description)
    if restriction.startswith("CONFLICT:"):
        evidence.concerns.append(
            "Conflicting country eligibility evidence; manual verification required: " + restriction
        )
        return []
    return (
        ["Description explicitly restricts applicant location/work authorization outside Egypt: " + restriction]
        if restriction
        else []
    )


def _experience_errors(evidence):
    experience = assess_experience(evidence.description)
    limit = settings.max_required_experience_years
    if experience.maximum_required_years is not None and experience.maximum_required_years > limit:
        return [
            f"Explicit mandatory experience requirement exceeds target ({experience.maximum_required_years:g} years; maximum configured {limit:g})",
            "Experience evidence: " + " | ".join(experience.required_evidence[:2]),
        ]
    if experience.maximum_preferred_years is not None and experience.maximum_preferred_years > limit:
        evidence.concerns.append(
            f"Above-target experience is listed as preferred, not mandatory ({experience.maximum_preferred_years:g} years)"
        )
    if experience.maximum_required_years is not None:
        evidence.reasons.append(
            f"Experience requirement within target (up to {experience.maximum_required_years:g} year(s)): "
            + " | ".join(experience.required_evidence[:2])
        )
    elif not experience.mentions:
        evidence.reasons.append("No explicit multi-year experience requirement detected")
    return []


def _location_errors(evidence):
    errors, reasons, concerns = assess_location(evidence.job, evidence.description)
    evidence.reasons.extend(reasons)
    evidence.concerns.extend(concerns)
    return errors


def _freshness_errors(evidence):
    fresh, reason = posting_age(evidence.job.posted_at)
    if not fresh:
        return [reason]
    evidence.reasons.append(reason)
    if evidence.job.date_kind != "posted":
        evidence.concerns.append("Only last-updated date is available; original posting date is unverified")
    return []


def _quality_notes(evidence):
    if evidence.job.description_quality != "full" and settings.require_full_description_for_match:
        label = (
            "Only metadata/tags are available"
            if evidence.job.description_quality == "metadata"
            else "Description completeness is unknown"
            if evidence.job.description_quality == "unknown"
            else "Only a source summary/snippet is available"
        )
        evidence.concerns.append(
            label + "; hidden mandatory requirements cannot be ruled out. Verify the full employer description"
        )
    if has(r.ENTRY, evidence.job.title):
        evidence.reasons.append("Entry-level wording in title")
    elif has(r.ENTRY, evidence.body):
        evidence.reasons.append("Entry-level wording in description")
    else:
        evidence.concerns.append("Experience level is unclear; verify the full listing")


def _decision(evidence):
    _quality_notes(evidence)
    tools = [name for name, patterns in r.AI_CODING_TOOLS.items() if has(patterns, evidence.body)]
    if tools:
        evidence.reasons.append("AI-assisted development tools: " + ", ".join(tools))
    title_entry = has(r.ENTRY, evidence.job.title)
    value = score(
        evidence.job.title.casefold(),
        evidence.skills,
        tools,
        title_entry=title_entry,
        body_entry=has(r.ENTRY, evidence.body),
        experience=assess_experience(evidence.description),
        local=is_local(evidence.job),
    )
    status = "review" if evidence.concerns or not title_entry or value < settings.min_match_score else "match"
    return status, value, evidence.reasons, evidence.concerns


def classify(job):
    description = clean_html(job.description)
    evidence = Evidence(
        job, description, f"{job.title} {description} {job.eligibility} {job.employment_type}".casefold()
    )
    errors = _title_errors(evidence)
    if errors:
        return "reject", 0, [], errors
    evidence.skills = _skills(evidence)
    if not evidence.skills:
        return "reject", 0, [], ["No relevant technology or AI-application skill detected"]
    evidence.reasons.append("Relevant skills: " + ", ".join(evidence.skills))
    for check in (_work_errors, _experience_errors, _location_errors, _freshness_errors):
        errors = check(evidence)
        if errors:
            return "reject", 0, evidence.reasons, evidence.concerns + errors
    return _decision(evidence)
