import pytest
from app.sources import workable

ITEM = {
    "title": "Junior Python Developer",
    "shortcode": "one",
    "url": "https://apply.workable.com/j/one",
    "city": "Riyadh",
    "country": "Saudi Arabia",
    "published_on": "2026-12-01",
    "description": "Python and Django. 0-1 years of experience.",
}


@pytest.mark.parametrize("field", ["telecommuting", "telecommute"])
def test_widget_and_legacy_remote_flags_survive_normalization(field):
    job = workable._parse({**ITEM, field: True}, "Example", "example")
    assert job.remote and job.workplace_type == "remote"


def test_all_structured_workplaces_survive_including_egypt():
    places = [{"city": "Riyadh", "country": "Saudi Arabia"}, {"city": "Cairo", "country": "Egypt"}]
    job = workable._parse({**ITEM, "locations": places}, "Example", "example")
    assert job.location == "Riyadh, Saudi Arabia; Cairo, Egypt"


def test_primary_workplace_is_kept_when_locations_are_absent():
    assert workable._parse(ITEM, "Example", "example").location == "Riyadh, Saudi Arabia"


def test_creation_date_remains_unverified_publication_evidence():
    job = workable._parse({**ITEM, "published_on": None, "created_at": "2026-12-02"}, "Example", "example")
    assert job.posted_at == "2026-12-02" and job.date_kind == "unknown"
