import ast
import os
from pathlib import Path
import subprocess
import pytest

PRODUCTION = [
    *Path("app").rglob("*.py"),
    *Path("jobhunter").rglob("*.py"),
    *Path(".github/scripts").rglob("*.py"),
    Path("run_once.py"),
]
ALL_PYTHON = [*PRODUCTION, *Path("tests").rglob("*.py")]


def _functions():
    return [
        (str(path), node.name, node.end_lineno - node.lineno + 1)
        for path in ALL_PYTHON
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def test_all_python_functions_are_at_most_twenty_lines():
    assert not [f"{path}:{name} ({length})" for path, name, length in _functions() if length > 20]


def test_no_browser_or_web_server_dependencies():
    dependencies = Path("requirements.txt").read_text().casefold()
    assert not any(name in dependencies for name in ("playwright", "selenium", "fastapi", "uvicorn"))


def test_only_telegram_issues_post_requests():
    callers = [
        str(path)
        for path in PRODUCTION
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "post"
    ]
    assert set(callers) == {"app/telegram.py"}


@pytest.mark.parametrize(
    "name",
    [
        "application_automation",
        "application_profile",
        "application_queue",
        "cover_letter",
        "cv",
        "resume",
        "referrals",
        "main",
    ],
)
def test_obsolete_modules_are_removed(name):
    assert not Path(f"app/{name}.py").exists()


def test_candidate_documents_are_not_versioned():
    assert not _tracked_files("*.pdf")
    assert not _tracked_files("cvs/**")
    assert not _tracked_files("private/**")


def _tracked_files(pattern):
    if not Path(".git").exists():
        return _exported_matches(pattern)
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    result = subprocess.run(
        ["git", "--no-optional-locks", "ls-files", "--", pattern],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    return result.stdout.splitlines()


def _exported_matches(pattern):
    if pattern == "*.pdf":
        return [str(path) for path in Path(".").rglob(pattern)]
    path = Path(pattern.removesuffix("/**"))
    return [str(path)] if path.exists() else []
