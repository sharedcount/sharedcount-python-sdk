# SharedCount Python SDK

A synchronous Python client for SharedCount's `/v1.0` API. It runs in your
application and supports URL lookups, account information, service status
and bulk jobs. Version 0.1 requires Python 3.9+ and Requests.

## Install from a checkout

Run these commands in the repository root. They install this checkout and
its dependencies. Registry availability has not been verified.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python -I -c 'from sharedcount import SharedCountApi'
```

For an offline tour, run `python -m examples` from the checkout. It starts
a local stub, runs [all seven operations](examples/__init__.py) with a dummy
key and prints sample responses. It requires no SharedCount account.

## Use the client

The following example makes live requests when you run it. Provide
`SHAREDCOUNT_API_KEY` through your application's secret store. Keep request
URLs out of logs because the API accepts the key in the query string.

```python
import os

from sharedcount import SharedCountApi

urls = [
    "https://example.org/article?q=a+b&lang=en#comments",
    "https://example.org/café%20menu",
]
with SharedCountApi(os.environ["SHAREDCOUNT_API_KEY"], timeout=10) as client:
    counts = client.get(urls[0])
    quota = client.quota()
    submitted = client.bulkPost(urls)
    if isinstance(submitted, dict) and isinstance(submitted.get("bulk_id"), str):
        first_poll = client.bulkGet(submitted["bulk_id"])
```

Check returned JSON for API errors before using it. Each `bulkGet` makes one
poll. A job may still be processing.

- `SharedCountApi(apiToken, subDomain='api', timeout=30)` defaults to
  `https://api.sharedcount.com/v1.0`. The original one- and two-argument
  forms still work. Use a trusted subdomain or base URL.
- The timeout is in seconds. Requests applies it to connection establishment
  and read inactivity separately. It is not a total elapsed-time limit.
  Set `client.timeout` to change it for subsequent requests.
- A client reuses a Requests session. Use a `with` block or call
  `client.close()` when finished. The writable `apiToken` and `url` properties
  and their original getter and setter methods still work.
- Pass the exact URL you want counted, including any existing escapes.
  The client encodes query values once. For example, `%2F` stays the
  literal text `%2F` after the server parses the query. Characters such
  as `+`, `&` and `#` stay part of the lookup URL. Bulk submissions use
  newline-separated UTF-8 text in the request body.

## Results and errors

All methods return the decoded JSON value unchanged, including lists,
scalars, `null` (Python `None`) and JSON errors on HTTP 4xx or 5xx.
An empty or invalid JSON response raises `ValueError` with the operation
and HTTP status. Invalid argument types also raise `ValueError`.

Catch `requests.Timeout` for timeouts and `requests.ConnectionError` for
connection failures. Both are subclasses of `requests.RequestException`,
which covers other transport errors. The client's error messages omit
the request query and response body.

## Development

From the checkout with the dependencies installed, run

```sh
python -m compileall -q sharedcount lib examples tests
python -m unittest discover -v
python -m examples
```

The tests use a threaded HTTP server on `127.0.0.1` and mock transport
failures. If local sockets are denied, a mock adapter handles prepared
requests in memory. Tests never require a real API key.

The historical checkout import `from lib.sharedcount_api import SharedCountApi`
is still available. Installed applications should use `from sharedcount import
SharedCountApi`. See [architecture and release notes](docs/architecture.md)
for the endpoint map, compatibility changes and local build checks.

[MIT license](LICENSE.txt)
