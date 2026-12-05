import json
import runpy
from pathlib import Path

SUMMARY = runpy.run_path(".github/scripts/report_summary.py")


def _valid_report():
    return {
        "classifications": {"match": 3, "review": 2, "reject": 8},
        "candidate_counts": {"core": 3, "review": 2, "stretch": 1},
        "selected_counts": {"core": 2, "review": 1, "stretch": 1},
        "telegram_messages_sent": 3,
        "delivery_failures": 1,
        "source_errors": [{"message": "private text", "url": "https://example.invalid"}],
        "cv": "private candidate information",
    }


def test_summary_contains_only_fixed_category_aggregates():
    summary = SUMMARY["render_summary"](_valid_report())
    assert "match 3, review 2, reject 8" in summary
    assert "core 3, review 2, stretch 1" in summary
    assert "3 delivered, 1 failed" in summary
    assert "private text" not in summary and "example.invalid" not in summary
    assert "private candidate information" not in summary


def test_missing_report_writes_unavailable_summary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "summary.md"
    report = tmp_path / "missing.json"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(output))
    assert SUMMARY["main"]([str(report)]) == 0
    assert output.read_text() == SUMMARY["UNAVAILABLE"]


def test_report_outside_workspace_is_unavailable(tmp_path, monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    output = tmp_path / "summary.md"
    report = tmp_path / "report.json"
    report.write_text(json.dumps(_valid_report()), encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(output))
    assert SUMMARY["main"]([str(report)]) == 0
    assert output.read_text() == SUMMARY["UNAVAILABLE"]


def test_malformed_or_incomplete_report_is_unavailable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "summary.md"
    report = tmp_path / "broken.json"
    report.write_text("{bad json", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(output))
    assert SUMMARY["main"]([str(report)]) == 0
    assert output.read_text() == SUMMARY["UNAVAILABLE"]
    assert SUMMARY["render_summary"]({"classifications": {"match": 1}}) == SUMMARY["UNAVAILABLE"]


def test_failed_delivery_counts_are_kept_in_summary():
    report = _valid_report()
    report["telegram_messages_sent"] = 0
    report["delivery_failures"] = 4
    assert "0 delivered, 4 failed" in SUMMARY["render_summary"](report)


def test_summary_rejects_boolean_and_negative_counts():
    report = _valid_report()
    report["candidate_counts"]["stretch"] = True
    assert SUMMARY["render_summary"](report) == SUMMARY["UNAVAILABLE"]


def test_symlink_loop_report_is_unavailable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "summary.md"
    report = tmp_path / "loop.json"
    report.symlink_to(report.name)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(output))
    assert SUMMARY["main"]([str(report)]) == 0
    assert output.read_text() == SUMMARY["UNAVAILABLE"]


def test_deeply_nested_report_is_unavailable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "summary.md"
    report = tmp_path / "nested.json"
    report.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(output))
    assert SUMMARY["main"]([str(report)]) == 0
    assert output.read_text() == SUMMARY["UNAVAILABLE"]
