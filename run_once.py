"""Compatibility entry point; use python -m jobhunter run for new schedules."""

import sys
from app.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["run", *sys.argv[1:]]))
