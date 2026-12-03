"""Keep workplace location separate from permission to work from Egypt."""

import json
import re
from app.config import settings
from app.matching import rules as r
from app.matching.scoring import has


def explicit_restriction(description):
    for segment in re.split(r"[\r\n•▪●◦]+|(?<=[.!?;])\s+", description):
        if any(pattern.search(segment) for pattern in r._CANDIDATE_LOCATION_RESTRICTIONS):
            return ("CONFLICT: " if re.search(r"\begypt\b", segment, re.I) else "") + segment[:240]
    return ""


def regional_eligibility(location, description):
    if has(r.REGIONAL_ELIGIBILITY, location):
        return True
    segments = re.split(r"[\r\n•▪●◦]+|(?<=[.!?;])\s+", description)
    return any(has(r.REGIONAL_ELIGIBILITY, s) and has(r.REGIONAL_ELIGIBILITY_CONTEXT, s) for s in segments)


def _explicit_country_eligibility(value):
    try:
        countries = json.loads(value.removeprefix("countries:v1:"))
    except (ValueError, TypeError):
        return "unknown", "Source candidate-country list could not be parsed"
    if not isinstance(countries, list) or not countries or not all(isinstance(c, str) and c.strip() for c in countries):
        return "unknown", "Source candidate-country list is missing or malformed"
    if any(c.strip().casefold() in {"egypt", "eg", "arab republic of egypt"} for c in countries):
        return "allowed", "Source candidate-country list permits Egypt"
    if any(c.strip().casefold() in {"worldwide", "unknown", "anywhere", "global"} for c in countries):
        return "unknown", "Source country labels need manual verification"
    return "blocked", "Source candidate-country list excludes Egypt: " + ", ".join(countries)


def _egypt_country(country):
    if not isinstance(country, dict):
        return False
    return (
        str(country.get("alpha2", "")).upper() == "EG"
        or str(country.get("name", "")).casefold() in {"egypt", "arab republic of egypt"}
        or str(country.get("slug", "")).casefold() in {"egypt", "arab-republic-of-egypt"}
    )


def _country_restriction(countries):
    if not countries or any(_egypt_country(country) for country in countries):
        return None
    names = [str(c.get("name") or c.get("alpha2") or "unknown") for c in countries if isinstance(c, dict)]
    return "blocked", "Himalayas candidate-location restrictions exclude Egypt; allowed countries: " + ", ".join(names)


def _offset(value):
    raw = str(value).upper().replace("UTC", "").replace("GMT", "").strip()
    try:
        if ":" not in raw:
            return float(raw)
        hours, minutes = raw.lstrip("+-").split(":", 1)
        return (-1 if raw.startswith("-") else 1) * (int(hours) + int(minutes) / 60)
    except ValueError:
        return None


def _timezone_restriction(timezones):
    offsets = [_offset(value) for value in timezones]
    if offsets and 2.0 not in offsets:
        if None in offsets:
            return "unknown", "Himalayas timezone restrictions need manual verification for Egypt"
        return "blocked", "Himalayas timezone restrictions exclude Egypt's standard UTC+2 offset"
    return "allowed", "Himalayas structured country/timezone restrictions permit Egypt"


def structured_eligibility(value):
    if value.startswith("countries:v1:"):
        return _explicit_country_eligibility(value)
    if value.startswith("countries:"):
        return "unknown", "Unsupported candidate-country metadata version"
    if not value.startswith("himalayas:v1:"):
        return None
    try:
        payload = json.loads(value.removeprefix("himalayas:v1:"))
    except (ValueError, TypeError):
        return "unknown", "Himalayas country restrictions could not be parsed"
    if not isinstance(payload, dict) or not all(
        payload.get(key) for key in ("locationRestrictionsPresent", "timezoneRestrictionsPresent")
    ):
        return "unknown", "Himalayas API did not supply complete country/timezone eligibility fields"
    countries, timezones = payload.get("locationRestrictions"), payload.get("timezoneRestrictions")
    if not isinstance(countries, list) or not isinstance(timezones, list):
        return "unknown", "Himalayas eligibility fields are malformed"
    return _country_restriction(countries) or _timezone_restriction(timezones)


def is_local(job):
    location = job.location.casefold()
    if any(re.search(rf"\b{re.escape(city)}\b", location) for city in r.LOCAL_CITIES):
        return True
    return not job.remote and "egypt" in location and not any(city in location for city in r.NON_LOCAL_EGYPT_CITIES)


def _country_list_excludes_egypt(value):
    if not value or has(r.EGYPT_ELIGIBILITY + [r"\begypt\b"], value):
        return False
    if has(r.REGIONAL_ELIGIBILITY, value):
        return False
    return has(r.RESTRICTED_COUNTRY_TERMS, value)


def _remote_proof(job, description):
    location = f"{job.location} {job.eligibility}".casefold()
    if _country_list_excludes_egypt(job.eligibility):
        return "blocked", "Source's candidate-country restrictions do not include Egypt"
    worldwide = has(r.WORLDWIDE_LOCATION_LABELS, location) or has(r.WORLDWIDE_ELIGIBILITY, description)
    egypt = has(r.EGYPT_ELIGIBILITY + [r"\begypt\b"], location) or has(r.EGYPT_ELIGIBILITY, description)
    if worldwide or egypt:
        return "allowed", "International remote eligibility mentions worldwide/Egypt"
    if regional_eligibility(location, description) and settings.allow_regional_emea:
        return "allowed", "Regional remote eligibility (EMEA/Africa/Middle East) permits Egypt"
    return "unknown", "Remote role does not confirm that applicants in Egypt are eligible"


def assess_location(job, description):
    structured = structured_eligibility(job.eligibility)
    if structured and structured[0] == "blocked":
        return [structured[1]], [], []
    if is_local(job):
        return [], ["Cairo/Giza/Mansoura/Smart Village location"], []
    if not (job.remote or job.workplace_type == "remote" or has(r.REMOTE_WORDS, job.location)):
        return ["On-site/hybrid location is not Cairo, Mansoura, Giza, or Smart Village"], [], []
    verdict, evidence = structured or _remote_proof(job, description)
    if verdict == "blocked":
        return [evidence], [], []
    return ([], [evidence], []) if verdict == "allowed" else ([], [], [evidence])
