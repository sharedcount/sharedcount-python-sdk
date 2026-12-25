import json
import unittest
from pathlib import Path

from sharedcount import SharedCountApi
from tests.stub import stub_server


FIXTURES = Path(__file__).parent / 'fixtures' / 'v1'


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((FIXTURES / 'manifest.json').read_bytes())

    def test_manifest(self):
        self.assertEqual(self.manifest['corpus'], 'sharedcount-api-fixtures')
        self.assertEqual(self.manifest['version'], 1)
        self.assertEqual(self.manifest['revision'], 2)
        self.assertEqual(self.manifest['api_version'], 'v1.0')
        self.assertEqual(self.manifest['served_providers'], ['Facebook', 'Pinterest'])
        cases = self.manifest['cases']
        self.assertEqual({case['endpoint'] for case in cases}, {
            'lookup', 'quota', 'usage', 'domain_whitelist', 'status', 'bulk_submit', 'bulk_poll',
        })
        self.assertEqual(len({case['id'] for case in cases}), len(cases))
        for case in cases:
            with self.subTest(case=case['id']):
                self.assertTrue((FIXTURES / case['file']).is_file(), case['file'])

    def test_client_against_corpus(self):
        with stub_server() as server, SharedCountApi('example') as client:
            client.url = server.base_url
            for case in self.manifest['cases']:
                with self.subTest(case=case['id']):
                    self.check_case(client, server, case)

    def check_case(self, client, server, case):
        endpoint = case['endpoint']
        request = case.get('request', {})
        query = request.get('query', {}).copy()
        lines = request.get('body_lines', [])
        # Some error fixtures specify only a response. Supply required arguments.
        if endpoint == 'lookup':
            query.setdefault('url', 'https://example.org/')
        elif endpoint == 'bulk_submit' and 'body_lines' not in request:
            lines = ['https://example.org/first', 'https://example.org/second']
        elif endpoint == 'bulk_poll':
            query.setdefault('bulk_id', '')

        call = {
            'lookup': lambda: client.get(query['url']),
            'quota': client.quota,
            'usage': client.usage,
            'domain_whitelist': client.getDomainWhiteList,
            'status': client.status,
            'bulk_submit': lambda: client.bulkPost(lines),
            'bulk_poll': lambda: client.bulkGet(query['bulk_id']),
        }[endpoint]

        status = case['status']
        raw = (FIXTURES / case['file']).read_bytes()
        server.reply = lambda method, path: (status, raw)
        server.calls.clear()
        if case['id'] in ('malformed_json', 'empty_body'):
            with self.assertRaisesRegex(ValueError, rf'invalid JSON \(HTTP {status}\)'):
                call()
        else:
            # Python returns decoded JSON even for HTTP errors, preserving every key.
            result = call()
            # Python equality treats False and True as 0 and 1, even in nested values.
            self.assertEqual(json.dumps(result, sort_keys=True),
                             json.dumps(json.loads(raw), sort_keys=True))
            if case['id'] == 'lookup_legacy_reddit_field':
                self.assertEqual(result['Reddit'], 0)
            elif case['id'] == 'usage':
                overages = [day['allow_overages'] for day in result.values()]
                self.assertIn(None, overages)
                self.assertIn(0, overages)
                for value in overages:
                    if value is not None:
                        self.assertIs(type(value), int)
                        self.assertIn(value, (0, 1))
            elif case['id'] == 'domain_whitelist':
                self.assertEqual(result['domains'], ['example.org', 'blog.example.org'])
                self.assertIs(result['whitelist_domains_enabled'], True)
            elif case['id'] == 'error_expired_bulk_id':
                self.assertEqual(status, 410)
                self.assertEqual(result['Type'], 'expired_bulk_id')
            elif case['id'] == 'bulk_submit_invalid_urls':
                self.assertEqual(result['error']['Failed urls'], 'not a url, ')

        params = {name: [value] for name, value in query.items()}
        if endpoint != 'status':
            params['apikey'] = ['example']
        body = '\n'.join(lines).encode('utf-8')
        # Python uses /v1.0 for the lookup root, spelled /v1.0/ in the corpus.
        path = case['path'].removesuffix('/') if endpoint == 'lookup' else case['path']
        self.assertEqual(server.calls, [(case['method'], path, params, body)])
        if endpoint == 'bulk_submit':
            # The corpus describes text/plain, but Python sends raw bytes without a header.
            if 'content_type' in request:
                self.assertEqual(request['content_type'], 'text/plain')
            self.assertIsNone(server.last_content_type)


if __name__ == '__main__':
    unittest.main()
