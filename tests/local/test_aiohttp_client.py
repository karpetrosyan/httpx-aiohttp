from __future__ import annotations

import asyncio
import ssl
import warnings
from unittest.mock import patch

import aiohttp
import httpx
import httpx2
import pytest
import trustme
from aiohttp import web
from aiohttp.client_reqrep import ConnectionKey

from httpx_aiohttp import HttpxAiohttpClient, transport
from httpx_aiohttp.httpx2 import Httpx2AiohttpClient
from httpx_aiohttp.httpx2 import transport as httpx2_transport
from httpx_aiohttp.httpx2.transport import AiohttpResponseStream as Httpx2AiohttpResponseStream
from httpx_aiohttp.transport import AiohttpResponseStream

CLIENTS = [
    (HttpxAiohttpClient, AiohttpResponseStream),
    (Httpx2AiohttpClient, Httpx2AiohttpResponseStream),
]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls,stream_cls", CLIENTS)
async def test_response_is_closed_after_request(client_cls, stream_cls) -> None:
    client = client_cls()

    original_aclose = stream_cls.aclose
    call_count = 0

    async def spy_aclose(self):
        nonlocal call_count
        call_count += 1
        return await original_aclose(self)

    with patch.object(stream_cls, "aclose", spy_aclose):
        await client.get("https://httpbin.org/get", timeout=600)

        assert call_count == 1


CONNECTION_KEY = ConnectionKey("example.com", 443, True, True, None, None, None)

EXC_CASES = [
    (lambda: aiohttp.ClientConnectorError(CONNECTION_KEY, OSError(61, "refused")), "ConnectError"),
    (lambda: aiohttp.ServerDisconnectedError(), "ConnectError"),
    (lambda: aiohttp.ClientOSError(54, "reset"), "ConnectError"),
    (lambda: aiohttp.ConnectionTimeoutError("connect"), "ConnectTimeout"),
    (lambda: aiohttp.SocketTimeoutError("read"), "ReadTimeout"),
    (lambda: aiohttp.ServerTimeoutError("timeout"), "TimeoutException"),
    (lambda: aiohttp.ClientPayloadError("payload"), "ReadError"),
]


@pytest.mark.parametrize("transport_module,httpx_module", [(transport, httpx), (httpx2_transport, httpx2)])
@pytest.mark.parametrize("make_exc,expected", EXC_CASES)
def test_aiohttp_exceptions_are_mapped(transport_module, httpx_module, make_exc, expected) -> None:
    with pytest.raises(httpx_module.HTTPError) as exc_info:
        with transport_module.map_aiohttp_exceptions():
            raise make_exc()

    assert type(exc_info.value) is getattr(httpx_module, expected)


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls", [HttpxAiohttpClient, Httpx2AiohttpClient])
async def test_cleared_cookies_are_not_resent(client_cls) -> None:
    seen_cookies = []

    async def handler(request: web.Request) -> web.Response:
        seen_cookies.append(request.headers.get("Cookie"))
        response = web.Response()
        response.set_cookie("sid", "abc")
        return response

    app = web.Application()
    app.router.add_get("/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    try:
        async with client_cls() as client:
            url = f"http://localhost:{port}/"
            await client.get(url)
            await client.get(url)
            client.cookies.clear()
            await client.get(url)
    finally:
        await runner.cleanup()

    assert seen_cookies == [None, "sid=abc", None]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls", [HttpxAiohttpClient, Httpx2AiohttpClient])
async def test_removed_default_headers_are_not_readded(client_cls) -> None:
    seen_headers = []

    async def handler(request: web.Request) -> web.Response:
        seen_headers.append(request.headers)
        return web.Response()

    app = web.Application()
    app.router.add_post("/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    try:
        async with client_cls() as client:
            for header in ("User-Agent", "Accept", "Accept-Encoding"):
                del client.headers[header]
            await client.post(f"http://localhost:{port}/", content=b"data")
    finally:
        await runner.cleanup()

    for header in ("User-Agent", "Accept", "Accept-Encoding", "Content-Type"):
        assert header not in seen_headers[0]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls", [HttpxAiohttpClient, Httpx2AiohttpClient])
async def test_url_is_not_rewritten(client_cls) -> None:
    seen_paths = []

    async def handler(request: web.Request) -> web.Response:
        seen_paths.append(request.raw_path)
        return web.Response()

    app = web.Application()
    app.router.add_get("/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    try:
        async with client_cls() as client:
            request = client.build_request("GET", f"http://localhost:{port}/a%7Eb%41?x=%7E&y=[1]")
            await client.send(request)
    finally:
        await runner.cleanup()

    assert seen_paths == [request.url.raw_path.decode()]


class SlowResolver(aiohttp.ThreadedResolver):
    async def resolve(self, *args, **kwargs):
        await asyncio.sleep(0.5)
        return await super().resolve(*args, **kwargs)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "client_cls,transport_module,httpx_module",
    [(HttpxAiohttpClient, transport, httpx), (Httpx2AiohttpClient, httpx2_transport, httpx2)],
)
async def test_pool_timeout_does_not_cap_connect(client_cls, transport_module, httpx_module) -> None:
    async def handler(request: web.Request) -> web.Response:
        return web.Response()

    app = web.Application()
    app.router.add_get("/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(resolver=SlowResolver()))
    timeout = httpx_module.Timeout(5, connect=3, pool=0.2)

    try:
        async with client_cls(transport=transport_module.AiohttpTransport(client=session), timeout=timeout) as client:
            response = await client.get(f"http://localhost:{port}/")
    finally:
        await runner.cleanup()

    assert response.status_code == 200


@pytest.mark.anyio
@pytest.mark.parametrize("transport_module,httpx_module", [(transport, httpx), (httpx2_transport, httpx2)])
async def test_max_connections_none_means_unlimited(transport_module, httpx_module) -> None:
    session = transport_module.AiohttpTransport(limits=httpx_module.Limits(max_connections=None)).get_client()

    try:
        assert session.connector.limit == 0
    finally:
        await session.close()


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls,httpx_module", [(HttpxAiohttpClient, httpx), (Httpx2AiohttpClient, httpx2)])
async def test_keepalive_expiry_none_reuses_connection(client_cls, httpx_module) -> None:
    async def handler(request: web.Request) -> web.Response:
        return web.Response()

    app = web.Application()
    app.router.add_get("/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    try:
        async with client_cls(limits=httpx_module.Limits(keepalive_expiry=None)) as client:
            url = f"http://localhost:{port}/"
            await client.get(url)
            response = await client.get(url)
    finally:
        await runner.cleanup()

    assert response.status_code == 200


@pytest.mark.parametrize("transport_module", [transport, httpx2_transport])
def test_http2_warning_does_not_use_root_logger(transport_module, caplog) -> None:
    transport_module.AiohttpTransport(http2=True)

    assert [record.name for record in caplog.records] == [transport_module.__name__]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls", [HttpxAiohttpClient, Httpx2AiohttpClient])
async def test_proxy_auth_is_sent_without_deprecated_api(client_cls) -> None:
    seen_headers = []

    async def handler(request: web.Request) -> web.Response:
        seen_headers.append(request.headers.get("Proxy-Authorization"))
        return web.Response()

    app = web.Application()
    app.router.add_get("/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    try:
        async with client_cls(proxy=f"http://user:pass@localhost:{port}") as client:
            with warnings.catch_warnings():
                warnings.simplefilter("error", DeprecationWarning)
                await client.get("http://example.invalid/")
    finally:
        await runner.cleanup()

    assert seen_headers == ["Basic dXNlcjpwYXNz"]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls,httpx_module", [(HttpxAiohttpClient, httpx), (Httpx2AiohttpClient, httpx2)])
async def test_proxy_auth_is_sent_on_connect(client_cls, httpx_module) -> None:
    seen_requests = []

    async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        seen_requests.append(await reader.readuntil(b"\r\n\r\n"))
        writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handler, "localhost", 0)
    port = server.sockets[0].getsockname()[1]

    try:
        async with client_cls(proxy=f"http://user:pass@localhost:{port}") as client:
            with warnings.catch_warnings():
                warnings.simplefilter("error", DeprecationWarning)
                with pytest.raises(httpx_module.ProxyError):
                    await client.get("https://example.invalid/")
    finally:
        server.close()

    assert seen_requests[0].startswith(b"CONNECT example.invalid:443 ")
    assert b"\r\nproxy-authorization: basic dxnlcjpwyxnz\r\n" in seen_requests[0].lower()


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls", [HttpxAiohttpClient, Httpx2AiohttpClient])
async def test_streamed_upload_through_authenticated_proxy(client_cls) -> None:
    seen_requests = []

    async def handler(request: web.Request) -> web.Response:
        seen_requests.append((request.headers.get("Proxy-Authorization"), await request.read()))
        return web.Response()

    app = web.Application()
    app.router.add_post("/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0)
    await site.start()
    port = runner.addresses[0][1]

    async def body():
        yield b"hello "
        yield b"world"

    try:
        async with client_cls(proxy=f"http://user:pass@localhost:{port}") as client:
            await client.post("http://example.invalid/", content=body())
    finally:
        await runner.cleanup()

    assert seen_requests == [("Basic dXNlcjpwYXNz", b"hello world")]


async def start_https_server(ca: trustme.CA) -> tuple[web.AppRunner, int]:
    async def handler(request: web.Request) -> web.Response:
        return web.Response()

    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ca.issue_cert("localhost").configure_cert(server_context)

    app = web.Application()
    app.router.add_get("/", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 0, ssl_context=server_context)
    await site.start()
    return runner, runner.addresses[0][1]


@pytest.mark.anyio
@pytest.mark.parametrize("client_cls,httpx_module", [(HttpxAiohttpClient, httpx), (Httpx2AiohttpClient, httpx2)])
async def test_verify_is_used_without_deprecated_api(client_cls, httpx_module) -> None:
    ca = trustme.CA()
    client_context = ssl.create_default_context()
    ca.configure_trust(client_context)
    runner, port = await start_https_server(ca)

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            async with client_cls(verify=client_context) as client:
                response = await client.get(f"https://localhost:{port}/")
            async with client_cls() as client:
                with pytest.raises(httpx_module.ConnectError):
                    await client.get(f"https://localhost:{port}/")
    finally:
        await runner.cleanup()

    assert response.status_code == 200


@pytest.mark.anyio
@pytest.mark.parametrize("transport_module,httpx_module", [(transport, httpx), (httpx2_transport, httpx2)])
async def test_provided_session_keeps_its_own_ssl_settings(transport_module, httpx_module) -> None:
    ca = trustme.CA()
    client_context = ssl.create_default_context()
    ca.configure_trust(client_context)
    runner, port = await start_https_server(ca)

    try:
        with warnings.catch_warnings():
            # Passing ssl to the connector is deprecated in aiohttp 4, but it still works there
            warnings.simplefilter("ignore", DeprecationWarning)
            session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=client_context))
        async with httpx_module.AsyncClient(transport=transport_module.AiohttpTransport(client=session)) as client:
            response = await client.get(f"https://localhost:{port}/")
    finally:
        await runner.cleanup()

    assert response.status_code == 200
