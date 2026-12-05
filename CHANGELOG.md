
## What's Changed in 0.3.0
### ✅ Testing

* run tests against aiohttp master by @karpetrosyan
* run httpx2 test suite and test against all supported aiohttp versions by @karpetrosyan
### 🐛 Bug Fixes

* pass ssl context per request instead of deprecated connector argument by @karpetrosyan
* stop using deprecated aiohttp BasicAuth and proxy_auth by @karpetrosyan
* do not configure the root logger on http2=True by @karpetrosyan
* do not crash on keepalive_expiry=None by @karpetrosyan
* treat max_connections=None as unlimited by @karpetrosyan
* do not let the pool timeout cap connection time by @karpetrosyan
* do not let yarl rewrite request URLs by @karpetrosyan
* do not let aiohttp re-add headers removed in httpx by @karpetrosyan
* do not allow aiohttp to handle cookies, only httpx by @karpetrosyan
* correct aiohttp exception mapping by @karpetrosyan
### 📚 Documentation

* update compatibility notes for timeouts, proxies and headers by @karpetrosyan
* highlight python code by @karpetrosyan
### 🚀 Features

* drop support for Python 3.9 by @karpetrosyan


### Contributors
* @karpetrosyan

**Full Changelog**: https://github.com/karpetrosyan/httpx-aiohttp/compare/0.2.0...0.3.0


## What's Changed in 0.2.0
### 📚 Documentation

* add docs source files by @karpetrosyan
### 🚀 Features

* feat: add optional httpx2 support via Httpx2AiohttpClient by @craigie-ant in [#34](https://github.com/karpetrosyan/httpx-aiohttp/pull/34)
* feat!: drop support for Python 3.8 by @craigie-ant in [#33](https://github.com/karpetrosyan/httpx-aiohttp/pull/33)


### Contributors
* @karpetrosyan
* @craigie-ant

**Full Changelog**: https://github.com/karpetrosyan/httpx-aiohttp/compare/0.1.12...0.2.0


## What's Changed in 0.1.12
### ⚙️ Miscellaneous Tasks

* fix git-cliff in ci by @karpetrosyan
### 🐛 Bug Fixes

* do not use `|` operator for 3.8 compat by @karpetrosyan
### 🚀 Features

* add 3.8 into the version matrix in CI by @karpetrosyan


### Contributors
* @karpetrosyan

**Full Changelog**: https://github.com/karpetrosyan/httpx-aiohttp/compare/0.1.11...0.1.12


## What's Changed in 0.1.11
### 🐛 Bug Fixes

* fix: fixes python 3.8 compatibility by @karpetrosyan in [#30](https://github.com/karpetrosyan/httpx-aiohttp/pull/30)
* fix: handle non-ascii headers correctly by @karpetrosyan in [#29](https://github.com/karpetrosyan/httpx-aiohttp/pull/29)


### Contributors
* @karpetrosyan

**Full Changelog**: https://github.com/karpetrosyan/httpx-aiohttp/compare/0.1.10...0.1.11


## What's Changed in 0.1.10
### ⚙️ Miscellaneous Tasks

* add git cliff for changelogs by @karpetrosyan
* improve CI by @karpetrosyan
### 🐛 Bug Fixes

* pass `BasicAuth` instead of deprecated tuple by @karpetrosyan


### Contributors
* @karpetrosyan
* @jamesbraza

**Full Changelog**: https://github.com/karpetrosyan/httpx-aiohttp/compare/0.1.9...0.1.10

