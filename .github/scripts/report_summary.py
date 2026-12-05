"""Write a fixed-category GitHub Actions summary from a discovery report."""

import argparse
import json
import os
from pathlib import Path

UNAVAILABLE = "## Job discovery summary\n\nReport unavailable.\n"
CLASSIFICATIONS = ("match", "review", "reject")
TIERS = ("core", "review", "stretch")
MAX_REPORT_BYTES = 1_000_000


def _counts(report: dict, key: str, labels: tuple[str, ...]) -> dict | None:
    values = report.get(key)
    if not isinstance(values, dict):
        return None
    for label in labels:
        value = values.get(label)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return None
    return {label: values[label] for label in labels}


def _number(report: dict, key: str) -> int | None:
    value = report.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _counts_text(values: dict, labels: tuple[str, ...]) -> str:
    return ", ".join(f"{label} {values[label]}" for label in labels)


def render_summary(report: object) -> str:
    if not isinstance(report, dict):
        return UNAVAILABLE
    classes = _counts(report, "classifications", CLASSIFICATIONS)
    candidates = _counts(report, "candidate_counts", TIERS)
    selected = _counts(report, "selected_counts", TIERS)
    sent = _number(report, "telegram_messages_sent")
    failures = _number(report, "delivery_failures")
    if any(value is None for value in (classes, candidates, selected, sent, failures)):
        return UNAVAILABLE
    return (
        "## Job discovery summary\n\n"
        f"- Classifications: {_counts_text(classes, CLASSIFICATIONS)}\n"
        f"- Candidate tiers: {_counts_text(candidates, TIERS)}\n"
        f"- Selected batch: {_counts_text(selected, TIERS)}\n"
        f"- Telegram: {sent} delivered, {failures} failed\n"
    )


def _read_report(path: Path) -> object:
    workspace = Path.cwd().resolve()
    report_path = path.resolve(strict=True)
    if not report_path.is_relative_to(workspace):
        raise ValueError("report must be inside the workspace")
    if report_path.stat().st_size > MAX_REPORT_BYTES:
        raise ValueError("report exceeds size limit")
    with report_path.open(encoding="utf-8") as stream:
        return json.load(stream)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    args = parser.parse_args(argv)
    try:
        summary = render_summary(_read_report(args.report))
    except (OSError, ValueError, RuntimeError):
        summary = UNAVAILABLE
    destination = os.getenv("GITHUB_STEP_SUMMARY")
    if destination:
        with Path(destination).open("a", encoding="utf-8") as stream:
            stream.write(summary)
    else:
        print(summary, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
