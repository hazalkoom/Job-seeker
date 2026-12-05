import pytest

from app.matching import classify, is_relevant_title
from app.matching.engine import experience_tier
from app.matching.experience import assess_experience
from app.matching.priority import candidate_rank, candidate_tier, select_candidates


def test_supporting_technologies_cannot_qualify_backend_alone(job_factory):
    job = job_factory(
        title="Junior Backend Developer",
        description="Junior backend role using SQL, Redis, Docker, Linux and pytest. 0-1 years.",
    )
    assert classify(job)[0] == "reject"


def test_generic_software_title_requires_web_duties(job_factory):
    role = job_factory(
        title="Junior Software Engineer",
        description="Build web APIs using Python. 0-1 years of experience.",
    )
    vague = job_factory(title="Junior Software Engineer", description="Use SQL and Linux. 0-1 years of experience.")
    assert classify(role)[0] != "reject"
    assert classify(vague)[0] == "reject"


def test_frontend_stack_needs_framework_or_javascript_html_css(job_factory):
    valid = job_factory(
        title="Junior Frontend Developer", description="JavaScript, HTML, CSS. 0-1 years of experience."
    )
    incidental = job_factory(title="Junior Frontend Developer", description="SQL and Linux. 0-1 years of experience.")
    assert classify(valid)[0] == "match"
    assert classify(incidental)[0] == "reject"


def test_mandatory_unsupported_stack_rejects_but_optional_alternative_does_not(job_factory):
    bad = job_factory(description="Junior backend role. Java is required; Python is optional. 0-1 years.")
    good = job_factory(
        description="Junior backend role. Java or Python with Django is required. 0-1 years of experience."
    )
    assert classify(bad)[0] == "reject"
    assert classify(good)[0] != "reject"


def test_framework_gaps_require_review_and_optional_frameworks_do_not_block(job_factory):
    required = job_factory(
        description="Junior backend using Python and Django; NestJS is required. 0-1 years of experience."
    )
    optional = job_factory(
        description="Junior backend using Python and Django; NestJS is optional. 0-1 years of experience."
    )
    assert classify(required)[0] == "review"
    assert any("NestJS framework gap" in note for note in classify(required)[3])
    assert classify(optional)[0] == "match"


def test_generic_software_engineering_web_duties_are_supported(job_factory):
    job = job_factory(
        title="Junior Software Engineer",
        description="Build backend web services using Python and Django. 0-1 years of experience.",
    )
    assert classify(job)[0] == "match"


def test_standalone_qa_support_and_workflow_specialists_are_excluded(job_factory):
    for title in ("QA Engineer", "Technical Support Engineer", "Workflow Automation Specialist"):
        assert classify(job_factory(title=title))[0] == "reject"


def test_mid_level_titles_pass_source_prefilters_for_assessment():
    assert is_relevant_title("Mid-level Backend Developer")
    assert is_relevant_title("Backend Engineer II")


def test_experience_ranges_keep_quotes_and_bounds():
    evidence = assess_experience("Requires 2-5 years of professional experience.")
    assert evidence.mentions[0].minimum_years == 2
    assert evidence.mentions[0].maximum_years == 5
    assert "2-5 years" in evidence.required_evidence[0]


def test_cpp_suffix_does_not_make_experience_open_ended():
    evidence = assess_experience("Requires 2 years of professional experience with C++.")
    assert evidence.mentions[0].maximum_years == 2
    assert evidence.mentions[0].bounded


def test_comma_separated_preferred_years_keep_their_classification():
    evidence = assess_experience("0-1 years of professional experience required, 4 years preferred.")
    assert len(evidence.mentions) == 2
    assert [mention.kind for mention in evidence.mentions] == ["required", "preferred"]
    assert evidence.maximum_preferred_years == 4


def test_semicolon_separated_preferred_years_keep_their_classification():
    evidence = assess_experience("0-1 years of professional experience required; 4 years preferred.")
    assert len(evidence.mentions) == 2
    assert [mention.kind for mention in evidence.mentions] == ["required", "preferred"]


def test_sentence_separated_preferred_years_keep_their_classification():
    evidence = assess_experience("0-1 years of professional experience required. 4 years preferred.")
    assert len(evidence.mentions) == 2
    assert [mention.kind for mention in evidence.mentions] == ["required", "preferred"]


def test_react_native_does_not_qualify_as_web_frontend(job_factory):
    job = job_factory(
        title="Junior Frontend Developer",
        description="Build React Native apps. 0-1 years of experience.",
    )
    assert classify(job)[0] == "reject"


def test_permitted_wider_ranges_are_stretch_not_two_year_requirements(job_factory):
    for bounds in ("1-4", "2-4", "2-5"):
        job = job_factory(description=f"Junior backend using Python and Django. Requires {bounds} years experience.")
        decision = classify(job)
        assert decision[0] == "review"
        assert experience_tier(job.title, job.description) == "stretch"
        assert not any("only two years" in item.lower() for item in decision[2])


def test_fixed_high_and_overwide_ranges_are_rejected(job_factory):
    for bounds in ("2+", "3+", "3-5", "2-6"):
        job = job_factory(description=f"Junior backend using Python and Django. Requires {bounds} years experience.")
        assert classify(job)[0] == "reject"


def test_open_ended_wording_is_not_a_bounded_two_year_requirement(job_factory):
    for wording in ("2 years or more", "2 years and above"):
        job = job_factory(description=f"Junior backend using Python and Django. Requires {wording} experience.")
        assert classify(job)[0] == "reject"


def test_mid_level_requires_permitted_bounded_range_and_stays_stretch(job_factory):
    title = "Mid-level Backend Developer"
    job = job_factory(title=title, description="Backend using Python and Django. Requires 2-4 years experience.")
    missing = job_factory(title=title, description="Backend using Python and Django.")
    assert classify(job)[0] == "review"
    assert experience_tier(title, job.description) == "stretch"
    assert classify(missing)[0] == "reject"


def test_explicit_no_experience_is_core_and_unstated_junior_is_review(job_factory):
    no_years = job_factory(description="Junior backend using Python and Django. Experience is not required.")
    unstated = job_factory(description="Junior backend using Python and Django.")
    assert experience_tier(no_years.title, no_years.description) == "core"
    assert candidate_tier(no_years, classify(no_years)) == "core"
    assert candidate_tier(unstated, classify(unstated)) == "review"


def test_preferred_one_year_requirement_does_not_create_a_core_tier(job_factory):
    job = job_factory(description="Junior backend using Python and Django. One year experience is preferred.")
    assert experience_tier(job.title, job.description) == "review"


def test_unconfirmed_eligibility_cannot_enter_selected_batch(job_factory):
    for value in ("countries:v1:[]", 'countries:v2:["Egypt"]'):
        uncertain = job_factory(remote=True, workplace_type="remote", location="Remote", eligibility=value)
        decision = classify(uncertain)
        assert decision[0] == "review"
        assert candidate_tier(uncertain, decision) == ""


def test_rank_orders_core_before_stretch_and_limits_stretch(job_factory):
    stretch = job_factory(
        source_id="stretch",
        url="https://example.org/jobs/stretch",
        description="Junior backend using Python and Django. Requires 2-5 years experience.",
    )
    core = job_factory(
        source_id="core",
        url="https://example.org/jobs/core",
        description="Junior backend using Python and Django. Requires 0-1 years experience.",
    )
    choices = [(stretch, classify(stretch)), (core, classify(core))]
    selected = select_candidates(choices, 10, 1)
    assert selected == [(core, classify(core)), (stretch, classify(stretch))]
    assert candidate_rank(core, classify(core)) < candidate_rank(stretch, classify(stretch))


def test_rank_applies_total_and_stretch_caps_after_core_priority(job_factory):
    core = job_factory(source_id="core", url="https://example.org/core")
    stretches = [
        job_factory(
            source_id=str(index),
            url=f"https://example.org/stretch/{index}",
            description="Junior backend using Python and Django. Requires 2-5 years experience.",
        )
        for index in range(6)
    ]
    candidates = [(job, classify(job)) for job in [*stretches, core]]
    selected = select_candidates(candidates, 3, 1)
    assert [candidate_tier(job, decision) for job, decision in selected] == ["core", "stretch"]


@pytest.mark.parametrize("title", ["Junior Backend Developer", "Mid-level Backend Developer"])
@pytest.mark.parametrize(
    "description",
    [
        "Requires 1 year of Python experience and 2-5 years of professional experience.",
        "Experience is not required. Requires 2-5 years of professional Python experience.",
    ],
)
def test_entry_wording_does_not_hide_mandatory_stretch_range(job_factory, title, description):
    job = job_factory(title=title, description=description)
    decision = classify(job)
    assert decision[0] == "review"
    assert experience_tier(title, job.description) == "stretch"
    assert candidate_tier(job, decision) == "stretch"
    assert select_candidates([(job, decision)], 1, 0) == []


@pytest.mark.parametrize("requirement", ["Experience is not required", "Requires 0-1 years", "Requires 1 year"])
def test_explicit_entry_experience_precedes_stronger_two_year_stack(job_factory, requirement):
    entry = job_factory(description=f"Junior Python backend. {requirement} of professional experience.")
    normal = job_factory(
        url="https://example.org/jobs/two-years",
        description="Junior Python, Django and Node.js backend. Requires 2 years of professional experience.",
    )
    candidates = [(normal, classify(normal)), (entry, classify(entry))]
    assert [candidate_tier(job, decision) for job, decision in candidates] == ["core", "core"]
    assert select_candidates(candidates, 1, 0) == [(entry, classify(entry))]


@pytest.mark.parametrize("entry_wording", ["Requires 1 year of Python experience", "Experience is not required"])
def test_mandatory_two_years_prevents_entry_experience_priority(job_factory, entry_wording):
    mixed = job_factory(description=f"Junior Python backend. {entry_wording}. Requires 2 years of experience.")
    normal = job_factory(
        url="https://example.org/jobs/two-years",
        description="Junior Python and Node.js backend. Requires 2 years of professional experience.",
    )
    candidates = [(mixed, classify(mixed)), (normal, classify(normal))]
    assert select_candidates(candidates, 1, 0) == [(normal, classify(normal))]
    assert not any("no prior professional experience required" in reason for reason in classify(mixed)[2])


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": "Junior Frontend Developer", "description": "Next.js is required. Requires 0-1 years experience."},
        {"description_quality": "summary"},
    ],
)
def test_entry_experience_reviews_precede_normal_two_year_core(job_factory, overrides):
    review = job_factory(url="https://example.org/jobs/review", **overrides)
    normal = job_factory(
        url="https://example.org/jobs/two-years",
        description="Junior Python and Node.js backend. Requires 2 years of professional experience.",
    )
    core = job_factory()
    candidates = [(normal, classify(normal)), (review, classify(review))]
    assert candidate_tier(review, classify(review)) == "review"
    assert select_candidates(candidates, 1, 0) == [(review, classify(review))]
    assert select_candidates([*candidates, (core, classify(core))], 1, 0) == [(core, classify(core))]


def test_mandatory_dotnet_cannot_be_rescued_by_optional_python(job_factory):
    job = job_factory(
        title="Junior Backend Developer",
        description="Must have .NET experience. Python is optional. 0-1 years of professional experience.",
    )
    decision = classify(job)
    assert decision[0] == "reject"
    assert any("Mandatory unsupported primary stack: .NET" in note for note in decision[3])


def test_required_dotted_nextjs_is_a_framework_review(job_factory):
    job = job_factory(
        title="Junior Frontend Developer",
        description="Must have Next.js experience. 0-1 years of professional experience.",
    )
    decision = classify(job)
    assert decision[0] == "review"
    assert any("Next.js framework gap" in note for note in decision[3])
    assert candidate_tier(job, decision) == "review"
