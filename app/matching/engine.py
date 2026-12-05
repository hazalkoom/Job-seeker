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
from app.matching import qualification as q
from app.matching.scoring import has, score

SOFT = [r"\bnot required\b", r"\bnot mandatory\b", r"\bpreferred\b", r"\boptional\b", r"\bnice to have\b", r"\bbonus\b"]
_NO_EXPERIENCE = re.compile(
    r"\b(?:no|without|zero)\s+(?:(?:prior|previous|professional|work)\s+)*experience\b"
    r"(?!\s+(?:with|in|of)\b)|"
    r"\bexperience\s+(?:is\s+)?not\s+(?:required|necessary|needed)\b",
    re.I,
)


@dataclass
class Evidence:
    job: Job
    description: str
    body: str
    skills: list[str] = field(default_factory=list)
    family: str = ""
    primary_stack: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)


def _required(patterns, body):
    return any(has(patterns, sentence) and not has(SOFT, sentence) for sentence in re.split(r"(?<=[.!?;\n])\s+", body))


def _title_errors(evidence):
    title = evidence.job.title.casefold()
    if not evidence.job.url.startswith(("https://", "http://")):
        return ["Missing valid application URL"]
    return _role_title_errors(evidence, title)


def _role_title_errors(evidence, title):
    if has(r.NON_ENGLISH_TITLE, title) or has(r.NON_ENGLISH_BODY, evidence.body):
        return ["Role requires non-English language fluency (e.g. French/German)"]
    if has(r.SENIOR_TITLE, title):
        return ["Senior/lead/manager/architect title"]
    excluded = r.IRRELEVANT_TITLE + r.QA_TARGET_ROLE + r.SUPPORT_TARGET_ROLE + r.AI_TARGET_ROLE
    if has(excluded, title):
        return ["Title is an excluded primary role"]
    stack_error = _excluded_stack_title_error(evidence, title)
    if stack_error:
        return stack_error
    if not has(r.TARGET_ROLE, title):
        return ["Title is outside the target developer roles"]
    evidence.family = q.role_family(title, evidence.body)
    if not evidence.family and evidence.job.description_quality != "full":
        evidence.family = "software"
        evidence.concerns.append("Web-development duties are unverified; review the full employer description")
    elif not evidence.family:
        return ["Description does not establish relevant web-development duties"]
    return []


def _excluded_stack_title_error(evidence, title):
    if not has(r.EXCLUDED_TITLE, title):
        return []
    unsupported = q.unsupported_required(evidence.body)
    if unsupported:
        return [unsupported]
    supported_alternative = q.title_has_supported_alternative(title, evidence.description)
    if not q.primary_evidence(evidence.description) or not supported_alternative:
        return ["Title focuses on an unsupported primary stack"]
    return []


def is_relevant_title(title):
    excluded = r.NON_ENGLISH_TITLE + r.SENIOR_TITLE + r.IRRELEVANT_TITLE + r.QA_TARGET_ROLE
    excluded += r.SUPPORT_TARGET_ROLE + r.AI_TARGET_ROLE
    return bool(title) and has(r.TARGET_ROLE, title) and not has(excluded, title)


def _skills(evidence):
    catalog = {**r.SKILLS, **r.AI_APPLICATION_SKILLS}
    return [name for name, patterns in catalog.items() if has(patterns, evidence.body)]


def _stack_errors(evidence):
    unsupported = q.unsupported_required(evidence.description)
    if unsupported:
        return [unsupported]
    evidence.primary_stack = q.primary_evidence(evidence.description)
    gaps = q.framework_gaps(evidence.description)
    if q.stack_qualifies(evidence.family, evidence.primary_stack, gaps):
        evidence.reasons.append("Matched primary stack: " + ", ".join(evidence.primary_stack or gaps))
        evidence.concerns.extend(gap + "; review framework experience" for gap in gaps)
        return []
    if evidence.job.description_quality != "full":
        evidence.concerns.append("Target primary stack is unverified; review the full employer description")
        return []
    return ["No role-appropriate primary web-development stack evidence"]


def _work_errors(evidence):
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
    limit = min(2, settings.max_required_experience_years)
    if has(r.MID_LEVEL_TITLE, evidence.job.title) and not _has_permitted_range(experience.mentions, limit):
        return ["Mid-level titles require an explicit permitted bounded experience range"]
    invalid = _invalid_experience(experience.mentions, limit)
    if invalid:
        return _invalid_experience_reasons(invalid)
    evidence.concerns.extend(_preferred_experience_notes(experience))
    if _explicit_no_experience(evidence.description) and experience.maximum_required_years is None:
        evidence.reasons.append("Experience evidence: no prior professional experience required")
    elif experience.maximum_required_years is not None:
        evidence.reasons.extend("Experience evidence: " + item for item in experience.required_evidence[:2])
    elif _entry_year_evidence(evidence.description):
        evidence.reasons.append("Experience evidence: " + _entry_year_evidence(evidence.description))
    elif not experience.mentions:
        evidence.reasons.append("No explicit multi-year experience requirement detected")
    return []


def _preferred_experience_notes(experience):
    maximum = experience.maximum_preferred_years
    if maximum is None or maximum <= 2:
        return []
    return [f"Above-target experience is preferred, not mandatory ({maximum:g} years)"]


def _has_permitted_range(mentions, limit):
    return any(
        m.kind == "required"
        and m.bounded
        and m.minimum_years < m.maximum_years
        and m.minimum_years <= limit
        and m.maximum_years <= 5
        for m in mentions
    )


def _invalid_experience(mentions, limit):
    return [
        m
        for m in mentions
        if m.kind == "required" and (not m.bounded or m.minimum_years > limit or m.maximum_years > 5)
    ]


def _invalid_experience_reasons(mentions):
    maximum = max(mention.maximum_years for mention in mentions)
    quote = " | ".join(mention.evidence for mention in mentions[:2])
    return [f"Mandatory experience requirement is outside the permitted range (up to {maximum:g} years)", quote]


def experience_tier(title, description):
    experience = assess_experience(description)
    limit = min(2, settings.max_required_experience_years)
    mentions = [mention for mention in experience.mentions if mention.kind == "required"]
    bounded = [
        m
        for m in mentions
        if m.bounded and m.minimum_years < m.maximum_years and m.minimum_years <= limit and m.maximum_years <= 5
    ]
    if has(r.MID_LEVEL_TITLE, title):
        return "stretch" if bounded else "reject"
    if bounded and max(m.maximum_years for m in bounded) > 2:
        return "stretch"
    return "core" if mentions or _explicit_no_experience(description) else "review"


def experience_priority(title: str, description: str) -> int:
    """Order all mandatory experience requirements before comparing stack strength."""
    if experience_tier(title, description) == "stretch":
        return 3
    required = [mention for mention in assess_experience(description).mentions if mention.kind == "required"]
    if required:
        return 0 if all(mention.bounded and mention.maximum_years <= 1 for mention in required) else 1
    return 0 if _explicit_no_experience(description) else 2


def _explicit_no_experience(description):
    return bool(_NO_EXPERIENCE.search(description))


def _entry_year_evidence(description):
    eligible = [
        mention
        for mention in assess_experience(description).mentions
        if mention.kind == "required" and mention.bounded and mention.maximum_years <= 1
    ]
    return eligible[0].evidence if eligible else ""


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
    elif not assess_experience(evidence.description).maximum_required_years:
        evidence.concerns.append("Junior role has unstated experience requirements; verify the full listing")
    else:
        evidence.concerns.append("Experience level is unclear; verify the full listing")


def _decision(evidence):
    _quality_notes(evidence)
    evidence.reasons.extend(_tool_notes(evidence))
    value = _decision_score(evidence)
    evidence.concerns.extend(_priority_concerns(evidence))
    title_entry = has(r.ENTRY, evidence.job.title)
    status = "review" if evidence.concerns or not title_entry or value < settings.min_match_score else "match"
    return status, value, evidence.reasons, evidence.concerns


def _tool_notes(evidence):
    tools = _tools(evidence)
    return ["AI-assisted development tools: " + ", ".join(tools)] if tools else []


def _tools(evidence):
    return [name for name, patterns in r.AI_CODING_TOOLS.items() if has(patterns, evidence.body)]


def _decision_score(evidence):
    title_entry = has(r.ENTRY, evidence.job.title)
    tools = _tools(evidence)
    value = score(
        evidence.job.title.casefold(),
        evidence.skills,
        tools,
        title_entry=title_entry,
        body_entry=has(r.ENTRY, evidence.body),
        experience=assess_experience(evidence.description),
        local=is_local(evidence.job),
    )
    return value


def _priority_concerns(evidence):
    tier = experience_tier(evidence.job.title, evidence.description)
    if tier == "stretch":
        return ["Stretch opportunity: permitted wider experience range or mid-level title"]
    return ["Review: junior role has unstated experience requirements"] if tier == "review" else []


def classify(job):
    description = clean_html(job.description)
    evidence = Evidence(
        job, description, f"{job.title} {description} {job.eligibility} {job.employment_type}".casefold()
    )
    errors = _title_errors(evidence)
    if errors:
        return "reject", 0, [], errors
    evidence.skills = _skills(evidence)
    for check in (_work_errors, _experience_errors, _location_errors, _freshness_errors):
        errors = check(evidence)
        if errors:
            return "reject", 0, evidence.reasons, evidence.concerns + errors
    errors = _stack_errors(evidence)
    if errors:
        return "reject", 0, evidence.reasons, evidence.concerns + errors
    if evidence.skills:
        evidence.reasons.append("Relevant skills: " + ", ".join(evidence.skills))
    return _decision(evidence)
