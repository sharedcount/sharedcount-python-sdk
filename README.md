# SharedCount Python SDK

**Legacy client, unarchived on GitHub.** The default branch ends at `d0206a4` (May 2020). No SharedCount-managed runtime or current registry publication was verified. It runs in the caller's Python process against [the SharedCount API](https://github.com/sharedcount/sharedcount-hetzner).

[lib/sharedcount_api.py](lib/sharedcount_api.py) defines `SharedCountApi` and uses Requests. It exposes lookup, quota, usage, domain allowlist, status and bulk submit/poll against `/v1.0`. Calls return decoded JSON. Bulk POST joins the input list with newlines. The constructor takes a key and optional subdomain, defaulting to `api`. Obtain the key from the caller's runtime secret store. Query strings can expose it in logs.

## Local validation and release

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install requests
python -m py_compile lib/sharedcount_api.py
python -c 'from lib.sharedcount_api import SharedCountApi; print(SharedCountApi.__name__)'
```

[setup.py](setup.py) declares `sharedcount` version `0.1` and Python 3.4–3.6 classifiers, but names a package directory absent from the checkout. Run imports from the source root until packaging is repaired and verified. There is no tracked test runner or publishing pipeline. Requests calls use no explicit timeout or HTTP status handling, and lookup URL parameters are concatenated. Exercise HTTP behavior against a stub with disposable values before release.
