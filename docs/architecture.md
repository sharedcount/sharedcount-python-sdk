# SharedCount SDK architecture

## Modules and request flow

`sharedcount/__init__.py` exports `SharedCountApi` from
`sharedcount/sharedcount_api.py`. The checkout's `lib/sharedcount_api.py`
re-exports the same class. Only `sharedcount` goes into the wheel, avoiding
a top-level `lib` package in the user's environment. The source distribution
also includes the compatibility module, examples, this architecture guide,
the changelog and tests.

1. The constructor assigns `apiToken` and `url` through their property setters.
   `getApiToken`, `setApiToken`, `getUrl` and `setUrl` remain public. The
   default base is `https://api.sharedcount.com/v1.0`. For a stub, set
   `client.url` to a trusted base including the version and no trailing slash.
2. Public methods validate their arguments and pass the method, path and
   data to `_request`. It reads the current properties and supplies `apikey`
   except on the status request.
3. A per-client `requests.Session` sends query values via `params=` and
   bulk data via `data=`. Caller input is never URL-decoded. Requests
   handles escaping, so the server recovers the original values after one
   query parse. The session can reuse connections and retain cookies.
   Use separate clients for independent accounts.
4. The helper calls `response.json()` for every HTTP status. The client
   performs no automatic polling or application-level retries.

## Endpoints

The [public API reference](https://www.sharedcount.com/api-docs/reference) shows
v1.1 examples. This client uses the v1.0 paths below.

| Public method | HTTP method and path | Query parameters | Body |
| --- | --- | --- | --- |
| `get(urlToCheck)` | GET `/v1.0` | `apikey`, `url` | None |
| `quota()` | GET `/v1.0/quota` | `apikey` | None |
| `usage()` | GET `/v1.0/usage` | `apikey` | None |
| `getDomainWhiteList()` | GET `/v1.0/domain_whitelist` | `apikey` | None |
| `status()` | GET `/v1.0/status` | None | None |
| `bulkPost(urlsToCheck)` | POST `/v1.0/bulk` | `apikey` | UTF-8 lines |
| `bulkGet(bulkId)` | GET `/v1.0/bulk` | `apikey`, `bulk_id` | None |

Tokens, lookup URLs and bulk IDs must be strings. Bulk input must be a
list. As before, each element is converted with `str()` and joined with a
single newline, with no extra terminator. An empty list sends an empty body.
The shared fixture manifest describes bulk submissions as `text/plain`.
For compatibility, the Python client sends the UTF-8 bytes without a
`Content-Type` header.

## Errors and compatibility changes in 1.0.0

Version 1.0.0 follows 0.8 on [PyPI](https://pypi.org/project/sharedcount/).

- Packaging now uses setuptools and `pyproject.toml` with Python 3.9+
  and Requests 2.32.4 or newer in the 2.x series. The old distutils files
  and generated manifest have been removed. Examples now run explicitly
  with `python -m examples` and make no requests on import.
- Query values containing reserved characters, Unicode or existing percent
  escapes now survive a round trip. Remove any caller-side escaping added
  solely to work around the old query concatenation. Bulk POST uses bytes
  so the body length includes all UTF-8 bytes.
- The optional third constructor argument and writable `timeout` default
  to 30 seconds per connect and read inactivity interval. Previously calls
  could wait indefinitely. The SDK passes explicit values to Requests.
  `None` disables the timeout. Zero, negative numbers and non-numeric
  strings raise `ValueError` at request time. Use `close()` or the context
  manager to release the session.
- HTTP error JSON still passes through unchanged. There is no
  `raise_for_status()` or response wrapper. Empty or malformed JSON now
  raises a plain `ValueError` identifying the operation and HTTP status.
  Original argument validation also raises `ValueError`.
- Transport errors now surface as `requests.Timeout`,
  `requests.ConnectionError` or the general `requests.RequestException`.
  More specific Requests exceptions are mapped to these categories.
  Messages omit query values and bodies, and the original exception is
  suppressed in normal tracebacks. HTTP debug logs and proxies can still
  record query strings. Keep real keys out of tests, logs and examples.

## Testing and release checks

Run `python -m unittest discover -v` from the repository root.
`tests/stub.py` records methods, paths, parsed parameters, content type and body bytes
from a threaded loopback server. If socket creation raises `PermissionError`,
the same fixture receives prepared Requests objects via a mocked adapter.
`tests/test_fixtures_v1.py` replays the shared [v1 corpus](../tests/fixtures/v1/manifest.json)
across all seven operations. SharedCount serves Facebook and Pinterest.
The historical Reddit field exercises pass-through of unknown keys.
`tests/test_sharedcount.py` also simulates transport exceptions and checks
the timeout passed for every method. `examples/__main__.py` runs
`examples.run(client)` against the fixture.

CI checks syntax, unit tests and the demo on Python 3.9 through 3.14 for
pushes and pull requests. A Python 3.14 job builds the sdist and a wheel
from it, installs the wheel in a fresh environment and checks the import
with the working directory excluded. To repeat this in a clean checkout
with the development environment active, run

```sh
python -m pip install build
python -m build
python -m venv .venv-wheel
.venv-wheel/bin/python -m pip install dist/*.whl
.venv-wheel/bin/python -m pip check
.venv-wheel/bin/python -I -c 'from sharedcount import SharedCountApi'
```

Inspect the archives and MIT license before any release decision. These
checks are local to the build environment. For the separate PyPI publishing
workflow, see the [release guide](https://github.com/sharedcount/sharedcount-python-sdk/blob/master/docs/RELEASING.md).
