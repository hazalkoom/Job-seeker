"""Network guard regressions use local/reserved addresses without contacting providers."""

import asyncio
import socket
from urllib.request import urlopen
import httpx
import pytest

URL = "http://127.0.0.1:9"


@pytest.mark.parametrize("method", ["get", "post", "request"])
def test_module_http_clients_cannot_access_network(method):
    request = getattr(httpx, method)
    args = ("GET", URL) if method == "request" else (URL,)
    with pytest.raises(AssertionError, match="Live network access"):
        request(*args, trust_env=False)


def test_sync_client_cannot_bypass_module_http_guard():
    with httpx.Client(trust_env=False) as client:
        with pytest.raises(AssertionError, match="Live network access"):
            client.get(URL)


async def _async_request():
    async with httpx.AsyncClient(trust_env=False) as client:
        await client.get("https://example.invalid/jobs")


def test_async_client_cannot_bypass_module_http_guard():
    with pytest.raises(AssertionError, match="Live network access"):
        asyncio.run(_async_request())


def test_urllib_cannot_bypass_httpx_guard():
    with pytest.raises(AssertionError, match="Live network access"):
        urlopen(URL, timeout=0.01)


@pytest.mark.parametrize("method", ["connect", "connect_ex"])
def test_direct_socket_connections_are_blocked(method):
    with pytest.raises(AssertionError, match="Live network access"):
        getattr(socket.socket, method)(None, ("127.0.0.1", 9))


def test_dns_resolution_is_blocked():
    with pytest.raises(AssertionError, match="Live network access"):
        socket.getaddrinfo("127.0.0.1", 9)


def test_connection_helper_is_blocked():
    with pytest.raises(AssertionError, match="Live network access"):
        socket.create_connection(("127.0.0.1", 9), timeout=0.01)


def test_mock_transport_still_supports_real_client_mapping():
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, json={"jobs": []}))
    with httpx.Client(transport=transport, trust_env=False) as client:
        assert client.get("https://example.invalid/jobs").json() == {"jobs": []}
