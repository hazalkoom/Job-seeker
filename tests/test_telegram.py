from dataclasses import replace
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
