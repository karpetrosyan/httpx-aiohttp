"""Pytest plugin that runs the upstream httpx2 test suite on top of the aiohttp transport."""

import typing as t

import httpx2
import pytest

from httpx_aiohttp.httpx2 import AiohttpTransport, Httpx2AiohttpClient

httpx2.AsyncClient = Httpx2AiohttpClient  # type: ignore[misc]
httpx2.AsyncHTTPTransport = AiohttpTransport  # type: ignore[misc,assignment]

# Part of the test id -> why the test can't pass on top of aiohttp.
DESELECTED = {
    "[trio": "aiohttp only supports asyncio",
    "websockets/": "needs the network_stream extension",
    "test_alias.py": "importing httpx_aiohttp imports httpx, which the alias tests forbid",
    "test_proxies_environ[Httpx2AiohttpClient-": "inspects the httpcore connection pool",
    "test_socks_proxy": "inspects the httpcore connection pool",
    "test_transport_options_forwarded_to_http_proxy_pool": "inspects the httpcore connection pool",
    "test_transport_retries_forwarded_to_socks_proxy_pool": "inspects the httpcore connection pool",
    "test_write_timeout": "aiohttp has no write timeout",
    "test_pool_timeout": "aiohttp has no pool timeout",
    "test_streamed_responses_open_at_event_loop_shutdown": "aiohttp warns about a session that is never closed",
}


def pytest_collection_modifyitems(config: pytest.Config, items: t.List[pytest.Item]) -> None:
    deselected = [item for item in items if any(part in item.nodeid for part in DESELECTED)]
    config.hook.pytest_deselected(items=deselected)
    items[:] = [item for item in items if item not in deselected]
