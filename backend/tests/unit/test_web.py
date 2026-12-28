"""The website importer must never reach a private address."""

import httpx
import pytest

from backend.rag import web
from backend.rag.errors import IngestError


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.5",
        "192.168.1.1",
        "172.16.0.1",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",  # noqa: S104 - checked as input, not bound to
        "::1",
        "fd00::1",
        "fe80::1",
        "::ffff:127.0.0.1",
        "64:ff9b::7f00:1",
        "::127.0.0.1",
        "::ffff:0:127.0.0.1",
        "fec0::1",
        "224.0.0.1",
    ],
)
def test_private_addresses_are_not_public(address):
    assert not web.is_public(address)


def test_normal_addresses_are_public():
    assert web.is_public("93.184.215.14") and web.is_public("2606:4700::6810:84e5")


@pytest.mark.parametrize(
    "url",
    ["ftp://example.com", "file:///etc/passwd", "http://user:pw@example.com", "http://a.com:6333"],
)
def test_only_plain_web_addresses(url):
    with pytest.raises(IngestError):
        web.check_address(httpx.URL(url))


@pytest.mark.anyio
@pytest.mark.parametrize("url", ["http://localhost", "http://127.1", "http://2130706433"])
async def test_names_that_resolve_to_this_machine_are_refused(url):
    with pytest.raises(IngestError, match="public"):
        await web.download(httpx.AsyncClient(), url, 1000)


@pytest.fixture
def fake_dns(monkeypatch):
    """example.com is public, internal.example is private."""

    async def resolve(host, port):
        address = {"example.com": "93.184.215.14", "internal.example": "10.0.0.5"}.get(host, host)
        if not web.is_public(address):
            raise IngestError("Only public web addresses can be imported.")
        return address

    monkeypatch.setattr(web, "resolve_public_address", resolve)


def client_for(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.anyio
async def test_connects_to_the_checked_address_but_keeps_the_host_name(fake_dns):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, headers={"content-type": "text/plain"}, text="hello")

    async with client_for(handler) as client:
        final, kind, text = await web.download(client, "https://example.com/a", 1000)
    assert (final, kind, text) == ("https://example.com/a", "text/plain", "hello")
    assert seen[0].url.host == "93.184.215.14"
    assert seen[0].headers["host"] == "example.com"
    assert seen[0].extensions["sni_hostname"] == "example.com"


@pytest.mark.anyio
@pytest.mark.parametrize("target", ["http://internal.example/", "http://169.254.169.254/latest"])
async def test_redirect_to_a_private_address_is_refused(fake_dns, target):
    requested = []

    def handler(request):
        requested.append(request)
        return httpx.Response(302, headers={"location": target})

    async with client_for(handler) as client:
        with pytest.raises(IngestError, match="public"):
            await web.download(client, "http://example.com/", 1000)
    assert len(requested) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(404), "status 404"),
        (httpx.Response(200, headers={"content-type": "image/png"}, content=b"x"), "HTML"),
        (httpx.Response(200, headers={"content-type": "text/plain"}, text="x" * 50), "too large"),
        (httpx.Response(302, headers={"location": "/again"}), "too many times"),
    ],
)
async def test_bad_responses_are_refused(fake_dns, response, message):
    async with client_for(lambda request: response) as client:
        with pytest.raises(IngestError, match=message):
            await web.download(client, "http://example.com/", 10)


@pytest.mark.anyio
async def test_international_names_use_the_same_ascii_form_everywhere(monkeypatch):
    looked_up, seen = [], []

    async def resolve(host, port):
        looked_up.append(host)
        return "93.184.215.14"

    def handler(request):
        seen.append(request)
        return httpx.Response(200, headers={"content-type": "text/plain"}, text="ok")

    monkeypatch.setattr(web, "resolve_public_address", resolve)
    async with client_for(handler) as client:
        await web.download(client, "https://straße.example/", 100)
    assert looked_up == ["xn--strae-oqa.example"]
    assert seen[0].headers["host"] == seen[0].extensions["sni_hostname"] == looked_up[0]
