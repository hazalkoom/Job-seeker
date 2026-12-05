from dataclasses import replace
import logging
import pytest
from app import telegram


def _enabled(monkeypatch):
    monkeypatch.setattr(
        telegram, "settings", replace(telegram.settings, telegram_bot_token="test-token", telegram_chat_id="123")
    )


def test_job_card_escapes_html_and_labels_uncertainty(job_factory):
    job = job_factory(title="Junior <Python> Developer", company="A & B")
    card = telegram.format_message(job, "review", 75, ["Python"], ["Verify country eligibility"])
    assert "&lt;Python&gt;" in card and "A &amp; B" in card
    assert "REVIEW" in card and "Verify country eligibility" in card


def test_stretch_card_shows_stack_and_actual_experience_evidence(job_factory):
    job = job_factory(description="Junior backend using Python and Django. Requires 2-5 years experience.")
    reasons = [
        "Matched primary stack: Python / Django",
        "Experience evidence: Requires 2-5 years experience.",
    ]
    card = telegram.format_message(
        job, "review", 90, reasons, ["Stretch opportunity: permitted wider experience range"]
    )
    assert "STRETCH" in card
    assert "Matched primary stack" in card and "2-5 years experience" in card


def test_job_link_is_a_manual_application_button():
    payload = telegram._payload("Card", "https://example.org/jobs/1")
    button = payload["reply_markup"]["inline_keyboard"][0][0]
    assert button["url"] == "https://example.org/jobs/1"
    assert "apply manually" in button["text"]


def test_rate_limited_send_retries_without_exposing_token(monkeypatch):
    _enabled(monkeypatch)
    responses = iter([(429, {"parameters": {"retry_after": 0}}), (200, {"ok": True})])
    monkeypatch.setattr(telegram, "_post", lambda _payload: next(responses))
    monkeypatch.setattr(telegram.time, "sleep", lambda _seconds: None)
    assert telegram.send_message("Card")


def test_rejected_send_is_not_success(monkeypatch):
    _enabled(monkeypatch)
    monkeypatch.setattr(telegram, "_post", lambda _payload: (403, {"ok": False}))
    assert not telegram.send_message("Card")


@pytest.mark.parametrize(
    "parameters,delay",
    [
        (None, 1),
        ([], 1),
        (["private-marker"], 1),
        ("private-marker", 1),
        ({"retry_after": "invalid"}, 1),
        ({"retry_after": None}, 1),
        ({"retry_after": float("nan")}, 1),
        ({"retry_after": float("inf")}, 1),
        ({"retry_after": 1000000}, 60),
        ({"retry_after": -5}, 0),
        ({"retry_after": "2.5"}, 2.5),
    ],
)
def test_rate_limit_retry_metadata_is_bounded_and_never_logged(monkeypatch, caplog, parameters, delay):
    _enabled(monkeypatch)
    caplog.set_level(logging.INFO, logger="app.telegram")
    responses = iter([(429, {"parameters": parameters}), (200, {"ok": True})])
    monkeypatch.setattr(telegram, "_post", lambda _payload: next(responses))
    delays = []
    monkeypatch.setattr(telegram.time, "sleep", delays.append)
    assert telegram.send_message("Card")
    assert delays == [delay]
    assert "private-marker" not in caplog.text and "test-token" not in caplog.text


def test_repeated_malformed_rate_limit_responses_stop_after_three_attempts(monkeypatch, caplog):
    _enabled(monkeypatch)
    calls, delays = [], []
    monkeypatch.setattr(telegram, "_post", lambda payload: calls.append(payload) or (429, {"parameters": ["private"]}))
    monkeypatch.setattr(telegram.time, "sleep", delays.append)
    assert not telegram.send_message("Card")
    assert len(calls) == 3 and delays == [1, 2]
    assert "private" not in caplog.text and "test-token" not in caplog.text


def test_transport_only_posts_to_telegram(monkeypatch):
    _enabled(monkeypatch)
    calls = []

    class Response:
        status_code = 200

        def json(self):
            return {"ok": True}

    monkeypatch.setattr(telegram.httpx, "post", lambda url, **kwargs: calls.append((url, kwargs)) or Response())
    assert telegram.send_message("Card", url="https://example.org/jobs/1")
    assert len(calls) == 1 and calls[0][0].startswith("https://api.telegram.org/bot")


def test_public_provider_credits_are_linked(job_factory):
    from app.telegram import format_message

    for source, label in (
        ("fourdayweek", "4dayweek.io"),
        ("workingnomads", "Working Nomads"),
        ("remotive", "Remotive"),
    ):
        message = format_message(job_factory(source=source), "review", 75, [], [])
        assert f">{label}</a>" in message
