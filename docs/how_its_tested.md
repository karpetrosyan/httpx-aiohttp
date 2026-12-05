# How it's tested?

httpx-aiohttp runs the original [httpx2](https://github.com/pydantic/httpx2) test suite on top of the aiohttp transport.

The `./scripts/httpx2_test` script downloads the tests of a pinned httpx2 release and runs them with a small pytest plugin (`tests/compat/httpx2_plugin.py`) that replaces the default async client and transport with the aiohttp-powered ones. The same plugin lists the tests that can't pass on top of aiohttp, each with the reason why. Currently, we are passing all 1400+ remaining tests.

Besides that, `./scripts/test` runs our own tests from `tests/local`.

## Supported aiohttp versions

Both scripts use the minimum supported aiohttp version (3.10.0) by default, so a change that needs a newer aiohttp fails locally. Set `AIOHTTP_VERSION` to run against another one:

```bash
AIOHTTP_VERSION="3.14.*" scripts/test
AIOHTTP_VERSION="3.14.*" scripts/httpx2_test
```

In CI, the tests run against every supported aiohttp minor version.

`AIOHTTP_VERSION=master` runs them against the unreleased aiohttp from its `master` branch (it needs Python 3.11+). CI does that too, in a job that is allowed to fail.
