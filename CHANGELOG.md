# Changelog

## 1.0.0

- Package `sharedcount` for Python 3.9+ with Requests 2.x and the MIT license.
- Mark this first modernized release as Beta in the package classifiers.
- Reuse a session across requests and add context manager support. The default
  timeout is 30 seconds for connection and read inactivity.
- Preserve nested URLs and existing percent escapes in queries and send bulk
  submissions as newline-separated UTF-8.
- Return decoded JSON unchanged, including HTTP errors and unknown fields.
  Report invalid JSON with the HTTP status and omit query data from transport errors.
- Test all seven operations offline with shared Facebook and Pinterest fixtures.
