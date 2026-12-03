"""Keep project-owned folder guides synchronized with their immediate files."""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import pytest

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


def _markdown_files():
    return [*Path(".").glob("*.md"), *(path for folder in _folders() for path in folder.glob("*.md"))]


def _missing_links(path):
    missing = []
    for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
        parsed = urlsplit(target.strip("<>"))
        if not parsed.scheme and not parsed.netloc and parsed.path:
            if not (path.parent / unquote(parsed.path)).exists():
                missing.append(target)
    return missing


def test_local_markdown_links_resolve_across_project_guides():
    assert not [(str(path), link) for path in _markdown_files() for link in _missing_links(path)]


@pytest.mark.parametrize(
    "target,missing",
    [
        ("missing.md", True),
        ("existing.md", False),
        ("existing.md#section", False),
        ("#section", False),
        ("https://example.invalid/doc", False),
        ("mailto:test@example.invalid", False),
        ("with%20space.md", False),
    ],
)
def test_link_validation_distinguishes_local_paths_from_external_urls(tmp_path, target, missing):
    guide = tmp_path / "README.md"
    guide.write_text(f"[link]({target})")
    (tmp_path / "existing.md").write_text("# Section")
    (tmp_path / "with space.md").write_text("# Space")
    assert bool(_missing_links(guide)) is missing
