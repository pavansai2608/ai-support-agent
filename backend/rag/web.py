"""Downloads one web page for import.

A business chooses the address, so this must not be usable to reach private machines
(server-side request forgery). Every address, including each redirect, is resolved first,
must be public, and the connection is made to exactly the address that was checked.
"""

import asyncio
import ipaddress
import socket

import httpx
import trafilatura

from backend.rag.documents import Page
from backend.rag.errors import IngestError

USER_AGENT = "SupportAgentBot/1.0 (website import)"
MAX_REDIRECTS = 3
ALLOWED_PORTS = {"http": 80, "https": 443}
# IPv6 ranges that can carry a private IPv4 address inside, or are deprecated local ranges.
BLOCKED_IPV6 = [
    ipaddress.ip_network(network)
    for network in ("64:ff9b::/96", "::/96", "::ffff:0:0:0/96", "fec0::/10")
]


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif any(ip in network for network in BLOCKED_IPV6):
            return False
    return ip.is_global and not ip.is_multicast


async def resolve_public_address(host: str, port: int) -> str:
    try:
        found = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as error:
        raise IngestError("The web address could not be found.") from error
    addresses = [str(entry[4][0]) for entry in found]
    if not addresses or not all(is_public(address) for address in addresses):
        raise IngestError("Only public web addresses can be imported.")
    return addresses[0]


def check_address(url: httpx.URL) -> None:
    if url.scheme not in ALLOWED_PORTS or not url.host:
        raise IngestError("The address must start with http:// or https://.")
    if url.userinfo:
        raise IngestError("The address must not contain a user name or password.")
    if url.port not in (None, ALLOWED_PORTS[url.scheme]):
        raise IngestError("Only the standard web ports are allowed.")


async def download(client: httpx.AsyncClient, address: str, max_bytes: int) -> tuple[str, str, str]:
    """Returns (final address, content type, text)."""
    url = httpx.URL(address)
    for _ in range(MAX_REDIRECTS + 1):
        check_address(url)
        # The ASCII (punycode) name, so the address lookup, Host header and TLS name agree.
        host = url.raw_host.decode("ascii")
        ip = await resolve_public_address(host, url.port or ALLOWED_PORTS[url.scheme])
        request = client.build_request(
            "GET",
            url.copy_with(host=ip),
            headers={"Host": url.netloc.decode(), "User-Agent": USER_AGENT},
            extensions={"sni_hostname": host},
        )
        response = await client.send(request, stream=True)
        try:
            if response.is_redirect:
                url = url.join(response.headers["location"])
                continue
            if response.status_code != 200:
                raise IngestError(f"The web page returned status {response.status_code}.")
            content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
            if content_type not in ("text/html", "text/plain"):
                raise IngestError("Only HTML or plain text pages can be imported.")
            body = bytearray()
            async for block in response.aiter_bytes():
                body.extend(block)
                if len(body) > max_bytes:
                    raise IngestError("The web page is too large.")
            text = body.decode(response.encoding or "utf-8", errors="replace")
            return str(url), content_type, text
        finally:
            await response.aclose()
    raise IngestError("The web page redirected too many times.")


async def read_web_page(address: str, max_bytes: int, timeout_seconds: float) -> list[Page]:
    try:
        async with asyncio.timeout(timeout_seconds):
            # trust_env=False: a proxy from the environment would bypass the address check.
            # No connection reuse: connections are keyed by IP, and each name must be
            # checked against the certificate on its own connection.
            async with httpx.AsyncClient(
                trust_env=False,
                timeout=timeout_seconds,
                limits=httpx.Limits(max_keepalive_connections=0),
            ) as client:
                final_url, content_type, text = await download(client, address, max_bytes)
    except (httpx.HTTPError, httpx.InvalidURL, TimeoutError) as error:
        raise IngestError("The web page could not be downloaded.") from error
    if content_type == "text/html":
        text = await asyncio.to_thread(trafilatura.extract, text, include_tables=True) or ""
    if not text.strip():
        raise IngestError("No readable text was found on the web page.")
    return [Page(text=text.strip(), url=final_url)]
