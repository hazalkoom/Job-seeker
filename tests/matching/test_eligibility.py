from datetime import datetime, timedelta, timezone
import json
import pytest

from app.matching import classify
from app.matching.eligibility import assess_location
from app.matching.priority import candidate_tier, select_candidates
from app.models import Job
from app.sources.himalayas import _eligibility_metadata, _location


DEFAULT_DESCRIPTION = "Junior Node.js backend developer. 0-1 years of experience. Remote role open worldwide."


def make_job(
    eligibility: str,
    description: str = ("Junior Node.js backend developer. 0-1 years of experience. Remote role open worldwide."),
) -> Job:
    return Job(
        source="himalayas",
        source_id="eligibility-test",
        title="Junior Backend Developer",
        company="Example",
        location="Remote",
        url="https://example.com/jobs/1",
        description=description,
        posted_at=(datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
        date_kind="posted",
        remote=True,
        workplace_type="remote",
        eligibility=eligibility,
        description_quality="full",
    )


def test_country_restrictions_override_generic_worldwide_description():
    metadata = _eligibility_metadata(
        {
            "locationRestrictions": [
                {"alpha2": "MK", "name": "North Macedonia", "slug": "north-macedonia"},
                {"alpha2": "PT", "name": "Portugal", "slug": "portugal"},
                {"alpha2": "RS", "name": "Serbia", "slug": "serbia"},
            ],
            "timezoneRestrictions": [],
        }
    )

    status, _, _, concerns = classify(make_job(metadata))

    assert status == "reject"
    assert any("exclude Egypt" in item for item in concerns)


def test_empty_country_and_timezone_lists_stay_uncertain():
    metadata = _eligibility_metadata(
        {
            "locationRestrictions": [],
            "timezoneRestrictions": [],
        }
    )

    status, _, _, concerns = classify(make_job(metadata, "Junior Node.js backend developer. 0-1 years."))

    assert status == "review"
    assert any("do not explicitly include Egypt" in item for item in concerns)


def test_timezone_overlap_without_egypt_country_permission_stays_uncertain():
    metadata = _eligibility_metadata({"locationRestrictions": [], "timezoneRestrictions": ["UTC+2"]})
    job = make_job(metadata, "Junior Node.js backend developer. 0-1 years.")
    assert classify(job)[0] == "review"


@pytest.mark.parametrize("countries", [[None], [{}], [{"name": ""}]])
def test_malformed_himalayas_country_entries_stay_unknown(job_factory, countries):
    payload = {
        "locationRestrictionsPresent": True,
        "timezoneRestrictionsPresent": True,
        "locationRestrictions": countries,
        "timezoneRestrictions": [],
    }
    job = job_factory(
        location="Remote worldwide",
        remote=True,
        workplace_type="remote",
        eligibility="himalayas:v1:" + json.dumps(payload),
    )
    status, _, _, concerns = classify(job)
    assert status == "review"
    assert any("not confirmed" in concern for concern in concerns)
    assert not any("exclude Egypt" in concern for concern in concerns)


def test_egypt_country_and_standard_timezone_are_allowed():
    metadata = _eligibility_metadata(
        {
            "locationRestrictions": [{"alpha2": "EG", "name": "Egypt", "slug": "egypt"}],
            "timezoneRestrictions": ["UTC+2", "UTC+3"],
        }
    )

    status, _, reasons, concerns = classify(
        make_job(
            metadata,
            "Junior Node.js backend developer. 0-1 years of experience.",
        )
    )

    assert status == "match"
    assert any("permit Egypt" in item for item in reasons)
    assert not concerns


def test_timezone_restriction_excluding_egypt_is_rejected():
    metadata = _eligibility_metadata(
        {
            "locationRestrictions": [],
            "timezoneRestrictions": ["UTC-5", "UTC-4"],
        }
    )

    status, _, _, concerns = classify(make_job(metadata))

    assert status == "reject"
    assert any("timezone restrictions exclude Egypt" in item for item in concerns)


def test_missing_structured_restrictions_stays_in_review():
    metadata = _eligibility_metadata({"title": "Junior Backend Developer"})

    status, _, _, concerns = classify(make_job(metadata))

    assert status == "review"
    assert any("did not supply complete" in item for item in concerns)


def test_country_restrictions_are_not_mislabeled_as_worksite_location():
    location = _location(
        {
            "locationRestrictions": [
                {"alpha2": "MK", "name": "North Macedonia", "slug": "north-macedonia"},
                {"alpha2": "PT", "name": "Portugal", "slug": "portugal"},
            ],
        }
    )

    assert location.startswith("Remote (candidate must be located in:")
    assert "Portugal" in location
    assert "North Macedonia" in location


def test_himalayas_search_filters_for_egypt(monkeypatch):
    from app.sources import himalayas

    seen = {}

    def fake_get_json(url, *, params=None):
        seen.update(params or {})
        return {"jobs": []}

    monkeypatch.setattr(himalayas, "get_json", fake_get_json)

    assert himalayas._search("junior backend developer") == []
    assert seen["country"] == "EG"


def test_country_allow_list_cannot_be_overridden_by_worldwide_description():
    status, _, _, concerns = classify(make_job("Germany, Portugal, Serbia"))

    assert status == "reject"
    assert any("candidate-country restrictions" in item.lower() for item in concerns)


def test_must_be_based_in_germany_rejects_even_if_worldwide_is_mentioned():
    status, _, _, concerns = classify(
        make_job(
            "",
            "Junior Node.js backend developer. 0-1 years of experience. "
            "This remote role is open worldwide. Applicants must be based in Germany.",
        )
    )

    assert status == "reject"
    assert any("restricts applicant location" in item.lower() for item in concerns)


def test_conflicting_country_statement_goes_to_review():
    status, _, _, concerns = classify(
        make_job(
            "",
            "Junior Node.js backend developer. 0-1 years of experience. "
            "Applicants must be based in Germany or Egypt; remote role.",
        )
    )

    assert status == "review"
    assert any("conflicting country eligibility" in item.lower() for item in concerns)


def test_malformed_structured_metadata_cannot_hide_foreign_only_restriction():
    description = "Applicants must be based in Germany. Junior Node.js developer. 0-1 years of experience."
    job = make_job("himalayas:v1:{malformed}", description)
    errors, _, _ = assess_location(job, description)
    assert errors and "Germany" in errors[0]
    assert classify(job)[0] == "reject"


def test_ordinary_foreign_office_mention_does_not_reject_remote_job():
    status, _, _, concerns = classify(
        make_job(
            "",
            "Junior Node.js backend developer. 0-1 years of experience. "
            "Our headquarters are in Germany, and applicants may work remotely from Egypt.",
        )
    )

    assert status == "match"
    assert not concerns


@pytest.mark.parametrize(
    "location", ["Remote GCC", "Remote UTC+2", "Remote UTC+0 to UTC+5", "Natively remote", "Remote CET"]
)
def test_timezone_or_gcc_does_not_prove_egypt_eligibility(job_factory, location):
    job = job_factory(location=location, remote=True, workplace_type="remote", eligibility="")
    status, _, _, concerns = classify(job)
    assert status == "review"
    assert any("applicants in Egypt" in concern for concern in concerns)


@pytest.mark.parametrize(
    "location,eligibility",
    [
        ("Remote; worldwide product users", ""),
        ("Remote", "Worldwide product users"),
        ("Remote", "Remote worldwide product usage"),
        ("Remote; Egypt office", ""),
        ("Remote", "Company has an Egypt office"),
        ("Remote; timezone overlap with EMEA", ""),
        ("Remote", "Company headquarters in the Middle East"),
    ],
)
def test_incidental_worldwide_or_egypt_mentions_do_not_prove_permission(job_factory, location, eligibility):
    job = job_factory(
        location=location,
        remote=True,
        workplace_type="remote",
        eligibility=eligibility,
        description="Junior Node.js backend developer. 0-1 years of experience.",
    )
    status, _, _, concerns = classify(job)
    assert status == "review"
    assert any("applicants in Egypt" in concern for concern in concerns)


def test_explicit_worldwide_location_label_remains_eligible(job_factory):
    job = job_factory(location="Remote worldwide", remote=True, workplace_type="remote", eligibility="")
    assert classify(job)[0] == "match"


def test_explicit_worldwide_applicant_permission_remains_eligible(job_factory):
    job = job_factory(
        location="Remote", remote=True, workplace_type="remote", eligibility="Open to applicants worldwide"
    )
    assert classify(job)[0] == "match"


def test_explicit_egypt_country_permission_remains_eligible(job_factory):
    job = job_factory(location="Remote", remote=True, workplace_type="remote", eligibility="Egypt")
    assert classify(job)[0] == "match"


@pytest.mark.parametrize("location", ["Remote EMEA", "Remote MENA", "Remote Africa", "Remote Middle East"])
def test_actual_egypt_inclusive_regions_remain_eligible(job_factory, location):
    job = job_factory(location=location, remote=True, workplace_type="remote", eligibility="")
    assert classify(job)[0] == "match"


def test_explicit_source_applicant_region_is_independent_of_office_location(job_factory):
    job = job_factory(location="London", remote=True, workplace_type="remote", eligibility="EMEA")
    assert classify(job)[0] == "match"
    assert candidate_tier(job, classify(job)) == "core"


@pytest.mark.parametrize(
    "countries,status", [(["Egypt", "Brazil"], "match"), (["EG"], "match"), (["Latvia"], "reject")]
)
def test_versioned_country_lists_override_worldwide_text(job_factory, countries, status):
    job = job_factory(location="Remote worldwide", remote=True, eligibility="countries:v1:" + json.dumps(countries))
    assert classify(job)[0] == status


@pytest.mark.parametrize("payload", ["[]", "{}", "null", "[1]", "[null]", '[""]', "broken"])
def test_malformed_country_evidence_stays_uncertain(job_factory, payload):
    job = job_factory(location="Remote worldwide", remote=True, eligibility="countries:v1:" + payload)
    assert classify(job)[0] == "review"


def test_unknown_country_metadata_version_stays_uncertain(job_factory):
    job = job_factory(location="Remote worldwide", remote=True, eligibility='countries:v2:["Egypt"]')
    assert classify(job)[0] == "review"


def test_plain_candidate_country_exclusion_overrides_cairo_worksite(job_factory):
    job = job_factory(location="Cairo, Egypt", eligibility="United States")
    status, _, _, concerns = classify(job)
    assert status == "reject"
    assert any("candidate-country restrictions" in item for item in concerns)


def test_malformed_candidate_metadata_blocks_local_shortcut(job_factory):
    job = job_factory(location="Cairo, Egypt", eligibility="countries:v1:broken")
    status, _, reasons, concerns = classify(job)
    assert status == "review"
    assert any("not confirmed" in item for item in concerns)
    assert not any("Cairo/Giza" in item for item in reasons)


def test_conflicting_candidate_eligibility_is_distinct_from_exclusion(job_factory):
    job = job_factory(location="Cairo, Egypt", eligibility="Applicants must be based in Germany or Egypt")
    status, _, _, concerns = classify(job)
    assert status == "review"
    assert any("Conflicting Egypt eligibility" in item for item in concerns)


@pytest.mark.parametrize(
    "context",
    [
        "Timezone overlap with EMEA is required.",
        "We serve customers across Africa in this remote role.",
        "Our headquarters location is in the Middle East.",
    ],
)
def test_regional_company_or_timezone_context_does_not_permit_egypt(job_factory, context):
    job = job_factory(
        location="Remote",
        remote=True,
        workplace_type="remote",
        eligibility="",
        description="Junior Python backend. 0-1 years of professional experience. " + context,
    )
    decision = classify(job)
    assert decision[0] == "review"
    assert any("applicants in Egypt" in concern for concern in decision[3])
    assert candidate_tier(job, decision) == ""
    assert select_candidates([(job, decision)], 1, 0) == []


@pytest.mark.parametrize(
    "permission",
    [
        "We are hiring across EMEA.",
        "Candidates based in Africa are eligible.",
        "This role is open to applicants from the Middle East.",
    ],
)
def test_explicit_regional_applicant_permission_remains_eligible(job_factory, permission):
    job = job_factory(
        location="Remote",
        remote=True,
        workplace_type="remote",
        eligibility="",
        description="Junior Python backend. 0-1 years of professional experience. " + permission,
    )
    assert classify(job)[0] == "match"
    assert candidate_tier(job, classify(job)) == "core"
