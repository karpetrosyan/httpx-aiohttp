# Compatibility

You may encounter some differences when working with alternative transports. This page describes the differences between the default transport and the aiohttp-powered one.

## Timeouts

Connect and read timeouts work for the aiohttp-powered transport. The write and pool timeouts are accepted but not enforced, because aiohttp has no equivalent for either. In particular, when the connection pool is exhausted, a request waits for a free connection for as long as it takes and never raises `httpx.PoolTimeout`.

```python
import asyncio

import httpx
from httpx_aiohttp import HttpxAiohttpClient


async def main() -> None:
    async with HttpxAiohttpClient() as client:
        response = await client.get("https://www.encode.io", timeout=httpx.Timeout(
            connect=5.0,
            read=5.0,
            write=None,  # Aiohttp doesn't support write timeout
            pool=None,  # Aiohttp doesn't support pool timeout
        ))
        print(response)

asyncio.run(main())
```

## Proxies

HTTP proxies will work as expected.

HTTPS proxies (`proxy="https://..."`) work for `http://` URLs on every supported Python version. For `https://` URLs they require Python 3.11 or newer, because the asyncio in older versions can't open a TLS connection inside another TLS connection; there the request fails with `httpx.ConnectError`. The proxy's certificate is verified with the client's `verify` setting, and `httpx.Proxy(ssl_context=...)` is ignored.

aiohttp doesn't have built-in support for SOCKS proxies like httpx does. If you want to use them, you can inject a third-party SOCKS implementation client session (such as [aiohttp-socks](https://pypi.org/project/aiohttp-socks/)) into the httpx client.

```python
import asyncio
from httpx_aiohttp import HttpxAiohttpClient

async def main() -> None:
    async with HttpxAiohttpClient(
        proxy="http://127.0.0.1:9001",  # you can use mitmproxy
    ) as client:
        response = await client.get("http://www.encode.io")
        print(response)


asyncio.run(main())
```

## Headers

With aiohttp 3.14 or newer, a request header that contains a control character (anything in `0x00`-`0x1F` except tab, or `0x7F`) is rejected with a plain `ValueError`, not an httpx exception. Older aiohttp versions raise the same `ValueError`, but only for carriage return and line feed.

## Event hooks

Event hooks will not work for the aiohttp-powered transport because hooks are called from httpcore, and aiohttp doesn't support them.

## Extensions

Extensions [trace](https://www.python-httpx.org/advanced/extensions/#trace), [target](https://www.python-httpx.org/advanced/extensions/#target), [stream_id](https://www.python-httpx.org/advanced/extensions/#stream_id) and [network_stream](https://www.python-httpx.org/advanced/extensions/#network_stream) are also not supported.
