"""Validate a discovery snapshot read-only before restoring or publishing it."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

REQUIRED_TABLES = {"jobs", "discovery_receipts"}


def validate(path: Path) -> None:
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        if database.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("Discovery history integrity check failed")
        tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not REQUIRED_TABLES <= tables:
            raise ValueError("Artifact is not discovery history; required tables are missing")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    validate(parser.parse_args().path)


if __name__ == "__main__":
    main()
