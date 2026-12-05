from __future__ import annotations

from unittest.mock import patch

import aiohttp
import httpx
import httpx2
import pytest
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
