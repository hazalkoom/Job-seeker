import httpx
from app.sources import common


def test_source_transport_only_uses_get_and_retries_temporary_errors(monkeypatch):
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return httpx.Response(503 if len(calls) == 1 else 200, json={"jobs": []}, request=httpx.Request("GET", url))

    monkeypatch.setattr(common.httpx, "get", get)
    monkeypatch.setattr(common.time, "sleep", lambda _seconds: None)
    assert common.get_json("https://example.org/jobs") == {"jobs": []}
    assert len(calls) == 2
