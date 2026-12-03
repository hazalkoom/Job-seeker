"""Small CLI for searching, listing sources, and inspecting stored jobs."""

import argparse
import json
import logging
import sqlite3
from app.discovery import run_once
from app.sources import enabled_sources
from app.storage import list_jobs


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jobhunter", description="Find relevant jobs and send Telegram links for manual applications"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Search all enabled sources and deliver new jobs")
    run.add_argument(
        "--dry-run", action="store_true", help="Preview results without database writes or Telegram messages"
    )
    commands.add_parser("sources", help="List enabled discovery connectors")
    jobs = commands.add_parser("jobs", help="Read local discovery history")
    jobs.add_argument("--status", choices=("match", "review", "reject"))
    jobs.add_argument("--limit", type=int, default=20, choices=range(1, 501), metavar="1..500")
    return parser


def _run(args):
    report = run_once(dry_run=args.dry_run)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    failed_sources = report["source_errors"] and len(report["source_errors"]) == len(report["source_counts"])
    return 1 if failed_sources or report["delivery_failures"] else 0


def main(argv=None):
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    args = build_parser().parse_args(argv)
    try:
        if args.command == "run":
            return _run(args)
        payload = (
            [name for name, _ in enabled_sources()] if args.command == "sources" else list_jobs(args.status, args.limit)
        )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        logging.error("Command failed: %s", exc)
        return 2
