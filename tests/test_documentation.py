"""Keep project-owned folder guides synchronized with their immediate files."""

from pathlib import Path

PROJECT_FOLDERS = ("app", "jobhunter", "data", "requirements", "tests", "docs", ".github")
IGNORED = {"__pycache__", ".pytest_cache", ".ruff_cache"}
DOCUMENTED_SUFFIXES = {".py", ".md", ".csv", ".lock", ".yml", ".yaml", ".json", ".toml"}


def _folders():
    return [
        path
        for root in PROJECT_FOLDERS
        for path in (Path(root), *Path(root).rglob("*"))
        if path.is_dir() and not IGNORED.intersection(path.parts)
    ]


def test_every_project_folder_has_a_readme():
    assert not [str(path) for path in _folders() if not (path / "README.md").is_file()]


def test_every_project_file_is_in_its_folder_inventory():
    missing = []
    for folder in _folders():
        guide = (folder / "README.md").read_text()
        missing.extend(
            str(path)
            for path in folder.iterdir()
            if path.is_file() and path.suffix in DOCUMENTED_SUFFIXES and path.name not in guide
        )
    assert not missing
