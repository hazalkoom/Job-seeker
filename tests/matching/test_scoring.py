import pytest
from app.matching import classify


@pytest.mark.parametrize(
    "title,description",
    [
        (
            "Junior Node.js Backend Developer",
            "Junior Node.js, Express, TypeScript, PostgreSQL, Docker and Linux. 0-1 years experience.",
        ),
        (
            "Junior Python Backend Engineer",
            "Junior Python, Django, FastAPI, PostgreSQL and Docker. 0-1 years experience.",
        ),
    ],
)
def test_strong_backend_roles_score_between_ninety_and_one_hundred(job_factory, title, description):
    status, score, _, _ = classify(job_factory(title=title, description=description))
    assert status == "match" and 90 <= score <= 100


def test_angular_fullstack_ranks_above_react_fullstack(job_factory):
    angular = job_factory(
        title="Junior Full-Stack Developer (Angular & Node.js)",
        description="Junior Angular TypeScript Node.js Express PostgreSQL Docker. 0-1 years experience.",
    )
    react = job_factory(
        title="Junior Full-Stack Developer (React & Node.js)",
        description="Junior React TypeScript Node.js Express PostgreSQL Docker. 0-1 years experience.",
    )
    assert 85 <= classify(angular)[1] <= 95
    assert 75 <= classify(react)[1] <= 85
    assert classify(angular)[1] > classify(react)[1]


def test_python_fullstack_keeps_the_secondary_frontend_ceiling(job_factory):
    job = job_factory(
        title="Junior Python Full-Stack Developer",
        description="Junior Python Django React PostgreSQL Docker. 0-1 years experience.",
    )
    assert classify(job)[1] <= 85


def test_standalone_technical_support_is_excluded(job_factory):
    job = job_factory(
        title="Junior Technical Support Engineer",
        description="Junior technical support troubleshooting APIs and SQL on Linux. 0-1 years experience.",
    )
    status, _, _, concerns = classify(job)
    assert status == "reject"
    assert any("excluded primary role" in concern for concern in concerns)
