"""Small CLI for searching, listing sources, and inspecting stored jobs."""

import argparse
import json
import logging
import sqlite3
from time import monotonic
from uuid import uuid4
from app.discovery import run_once
from app.diagnostics import collect_diagnostics
from app.sources import enabled_sources
from app.storage import list_jobs

LOG = logging.getLogger(__name__)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jobhunter", description="Find relevant jobs and send Telegram links for manual applications"
    )
    parser.add_argument("--verbose", action="store_true", help="Log application progress without HTTP request URLs")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Search all enabled sources and deliver new jobs")
    run.add_argument(
        "--dry-run", action="store_true", help="Preview results without database writes or Telegram messages"
    )
    commands.add_parser("sources", help="List enabled discovery connectors")
    commands.add_parser("doctor", help="Inspect local readiness and history without network or writes")
    jobs = commands.add_parser("jobs", help="Read local discovery history")
    jobs.add_argument("--status", choices=("match", "review", "reject"))
    jobs.add_argument("--limit", type=int, default=20, choices=range(1, 501), metavar="1..500")
    return parser


def _run(args):
    started = monotonic()
    LOG.info("run_started dry_run=%s", args.dry_run)
    report = run_once(dry_run=args.dry_run)
    report.update(run_id=args.run_id, elapsed_seconds=round(monotonic() - started, 3))
    LOG.info("run_complete elapsed_seconds=%s", report["elapsed_seconds"])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    failed_sources = report["source_errors"] and len(report["source_errors"]) == len(report["source_counts"])
    return 1 if failed_sources or report["delivery_failures"] else 0


def _configure_logging(verbose):
    run_id = uuid4().hex
    logging.basicConfig(level=logging.WARNING, format=f"%(levelname)s %(name)s run_id={run_id}: %(message)s")
    logging.getLogger("app").setLevel(logging.INFO if verbose else logging.WARNING)
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    return run_id


def _command_error(exc):
    if isinstance(exc, sqlite3.Error):
        hint = "Check DATABASE_PATH, permissions and SQLite history integrity."
    elif isinstance(exc, OSError):
        hint = "Check local file paths and permissions."
    else:
        hint = "Check configuration; delivery requires TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."
    LOG.error("command_failed error=%s; %s See docs/OPERATIONS.md.", type(exc).__name__, hint)


def _inspect(args):
    if args.command == "doctor":
        payload = collect_diagnostics()
        code = 2 if payload["database"]["state"] in {"error", "incompatible"} else 0
    else:
        payload = (
            [name for name, _ in enabled_sources()] if args.command == "sources" else list_jobs(args.status, args.limit)
        )
        code = 0
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return code


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.run_id = _configure_logging(args.verbose)
    try:
        if args.command == "run":
            return _run(args)
        return _inspect(args)
    except (ValueError, OSError, sqlite3.Error) as exc:
        _command_error(exc)
        return 2
