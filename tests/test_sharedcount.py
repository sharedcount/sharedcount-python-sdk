import json
import unittest
from contextlib import ExitStack
from unittest.mock import patch

import requests

from examples import run
from lib.sharedcount_api import SharedCountApi as LegacyApi
from sharedcount import SharedCountApi
from tests.stub import stub_server


class CompatibilityTests(unittest.TestCase):
    def test_source_import_and_defaults(self):
        self.assertIs(LegacyApi, SharedCountApi)
        with LegacyApi(apiToken='example') as client:
            self.assertEqual(client.apiToken, 'example')
            self.assertEqual(client.getApiToken(), client.apiToken)
            self.assertEqual(client.url, 'https://api.sharedcount.com/v1.0')
            self.assertEqual(client.getUrl(), client.url)
            self.assertEqual(client.timeout, 30)

    def test_properties_and_explicit_accessors(self):
        with SharedCountApi('first', subDomain='custom', timeout=4) as client:
            self.assertEqual(client.url, 'https://custom.sharedcount.com/v1.0')
            self.assertEqual(client.timeout, 4)
            client.apiToken = 'second'
            client.url = 'https://example.org/a'
            self.assertEqual(client.getApiToken(), 'second')
            self.assertEqual(client.getUrl(), 'https://example.org/a')
            client.setApiToken('third')
            client.setUrl('https://example.org/b')
            self.assertEqual(client.apiToken, 'third')
            self.assertEqual(client.url, 'https://example.org/b')

    def test_validation_before_http(self):
        with self.assertRaisesRegex(ValueError, 'Api token must be a string'):
            SharedCountApi(None)
        with patch.object(requests.Session, 'request') as request, SharedCountApi('example') as client:
            with self.assertRaisesRegex(ValueError, 'Api token must be a string'):
                client.apiToken = 123
            self.assertEqual(client.apiToken, 'example')
            with self.assertRaisesRegex(ValueError, 'Url must be a string'):
                client.get(None)
            with self.assertRaisesRegex(ValueError, 'Array must be provided'):
                client.bulkPost(('one', 'two'))
            with self.assertRaisesRegex(ValueError, 'Bulk id must be a string'):
                client.bulkGet(123)
            request.assert_not_called()

    def test_context_closes_session_on_failure(self):
        with patch.object(requests.Session, 'close') as close:
            with self.assertRaises(ValueError):
                with SharedCountApi('example') as client:
                    client.get(None)
            close.assert_called_once_with()

    def test_context_returns_client_and_closes_on_success(self):
        client = SharedCountApi('example')
        with patch.object(client._session, 'close') as close:
            with client as entered:
                self.assertIs(entered, client)
                close.assert_not_called()
            close.assert_called_once_with()

    def test_explicit_none_timeout_is_forwarded(self):
        with stub_server() as server, SharedCountApi('example', timeout=None) as client:
            client.url = server.base_url
            with patch.object(client._session, 'request', wraps=client._session.request) as request:
                self.assertEqual(client.status(), {'path': '/v1.0/status'})
                self.assertIsNone(request.call_args.kwargs['timeout'])

    def test_invalid_timeouts_are_rejected_by_requests(self):
        # Keep Requests' adapter validation active even when sockets are unavailable.
        for timeout in (0, -1, 'invalid'):
            with self.subTest(timeout=timeout), SharedCountApi('example', timeout=timeout) as client:
                client.url = 'http://127.0.0.1/v1.0'
                client._session.trust_env = False
                self.assertEqual(client.timeout, timeout)
                with patch('urllib3.connectionpool.HTTPConnectionPool.urlopen') as urlopen:
                    with self.assertRaisesRegex(ValueError, '(?i)timeout'):
                        client.status()
                    urlopen.assert_not_called()


class RequestTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.server = stack.enter_context(stub_server())
        self.client = stack.enter_context(SharedCountApi('example'))
        self.client.url = self.server.base_url

    def test_account_and_status_endpoints(self):
        for method, suffix, params in [
            (self.client.quota, '/quota', {'apikey': ['example']}),
            (self.client.usage, '/usage', {'apikey': ['example']}),
            (self.client.getDomainWhiteList, '/domain_whitelist', {'apikey': ['example']}),
            (self.client.status, '/status', {}),
        ]:
            with self.subTest(method=method.__name__):
                path = '/v1.0' + suffix
                self.assertEqual(method(), {'path': path})
                self.assertEqual(self.server.calls.pop(), ('GET', path, params, b''))

    def test_stub_records_blank_and_valueless_fields(self):
        self.server.handle('GET', '/v1.0?x=1&&flag&empty=&x=2&', b'')
        params = {'x': ['1', '2'], 'flag': [''], 'empty': ['']}
        self.assertEqual(self.server.calls.pop(), ('GET', '/v1.0', params, b''))

    def test_lookup_round_trip(self):
        self.client.apiToken = 'a+b &c=é#%20'
        for url in [
            'https://example.org',
            'https://example.org/?x=1&&flag&empty=&x=2&',
            'https://example.org/?x=1&y=a=b?c&x=2#fragment&apikey=another',
            'https://example.org/a%2Fb?escaped=%26%3D%23%2B%20&literal=%25',
            'https://例子.测试/été au café?q=一+二 &emoji=🌍#résumé',
            '',
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(urlToCheck=url), {'path': '/v1.0'})
                params = {'apikey': [self.client.apiToken], 'url': [url]}
                self.assertEqual(self.server.calls.pop(), ('GET', '/v1.0', params, b''))

    def test_bulk_submission_and_poll(self):
        job = 'a+b&part=1 ?#%20é'
        self.server.reply = lambda method, path: (200, json.dumps({'bulk_id': job}).encode())
        urls = ['https://example.org/?x=1&y=2#z', 'https://例子.测试/café+%2F', 42]
        submitted = self.client.bulkPost(urlsToCheck=urls)
        self.assertEqual(submitted, {'bulk_id': job})
        body = 'https://example.org/?x=1&y=2#z\nhttps://例子.测试/café+%2F\n42'.encode()
        self.assertEqual(self.server.calls.pop(), (
            'POST', '/v1.0/bulk', {'apikey': ['example']}, body
        ))
        self.server.reply = lambda method, path: (200, b'[{"count":2}]')
        self.assertEqual(self.client.bulkGet(bulkId=submitted['bulk_id']), [{'count': 2}])
        self.assertEqual(self.server.calls.pop(), (
            'GET', '/v1.0/bulk', {'apikey': ['example'], 'bulk_id': [job]}, b''
        ))

    def test_empty_bulk_list(self):
        self.client.bulkPost([])
        self.assertEqual(self.server.calls, [('POST', '/v1.0/bulk', {'apikey': ['example']}, b'')])

    def test_usage_preserves_enabled_overages_as_integer(self):
        self.server.reply = lambda method, path: (200, b'{"2026-12-26":{"allow_overages":1}}')
        value = self.client.usage()['2026-12-26']['allow_overages']
        self.assertIs(type(value), int)
        self.assertEqual(value, 1)

    def test_json_returns_unchanged_including_http_errors(self):
        for status, value in [
            (200, None), (200, 7), (200, 'ok'), (200, False),
            (401, {'error': 'unauthorized'}), (429, {'retry': 10}), (503, ['busy']),
        ]:
            with self.subTest(status=status, value=value):
                self.server.reply = lambda method, path: (status, json.dumps(value).encode())
                self.assertEqual(self.client.quota(), value)

    def test_non_json_errors_include_status_and_omit_query_and_body(self):
        for status, body in [(200, b'{oops'), (204, b''), (502, b'<html>private</html>')]:
            with self.subTest(status=status):
                self.server.reply = lambda method, path: (status, body)
                with self.assertRaises(ValueError) as caught:
                    self.client.get('https://example.org/')
                self.assertEqual(str(caught.exception),
                                 f'SharedCount GET /v1.0 returned invalid JSON (HTTP {status})')

    def test_example_reuses_session_and_sets_timeout_on_every_call(self):
        session = self.client._session
        with patch.object(session, 'request', wraps=session.request) as request:
            result = run(self.client)
            self.assertEqual(result['batch'], {'path': '/v1.0/bulk'})
            self.assertEqual(len(self.server.calls), 7)
            self.assertEqual([call.kwargs['timeout'] for call in request.call_args_list], [30] * 7)
            self.client.timeout = 1.5
            self.client.status()
            self.assertEqual(request.call_args.kwargs['timeout'], 1.5)

    def test_example_skips_poll_without_a_job(self):
        for status, submission in [
            (429, {'error': 'quota'}),
            (200, {'count': 0, 'bulk_id': '', 'error': {'Failed urls': 'bad url, '}}),
            (200, {'bulk_id': 123}),
        ]:
            with self.subTest(submission=submission):
                self.server.calls.clear()
                self.server.reply = lambda method, path: (status, json.dumps(submission).encode())
                result = run(self.client)
                self.assertEqual(result['submission'], submission)
                self.assertIsNone(result['batch'])
                self.assertFalse(any(method == 'GET' and path == '/v1.0/bulk'
                                     for method, path, _, _ in self.server.calls))

    def test_transport_failures_omit_request_details(self):
        for failure, expected, message in [
            (requests.Timeout, requests.Timeout, 'timed out'),
            (requests.ReadTimeout, requests.Timeout, 'timed out'),
            (requests.ConnectTimeout, requests.Timeout, 'timed out'),
            (requests.ConnectionError, requests.ConnectionError, 'connection failed'),
            (requests.RequestException, requests.RequestException, 'failed (RequestException)'),
            (requests.TooManyRedirects, requests.RequestException, 'failed (TooManyRedirects)'),
        ]:
            with self.subTest(failure=failure):
                error = failure(f'/v1.0/usage?apikey={self.client.apiToken}')
                with patch.object(self.client._session, 'request', side_effect=error):
                    with self.assertRaises(expected) as caught:
                        self.client.usage()
                self.assertIs(type(caught.exception), expected)
                self.assertEqual(str(caught.exception), f'SharedCount GET /v1.0/usage {message}')
                self.assertNotIn(self.client.apiToken, str(caught.exception))
                self.assertTrue(caught.exception.__suppress_context__)


if __name__ == '__main__':
    unittest.main()
