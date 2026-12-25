"""Local HTTP fixture shared by the unit tests and offline example."""

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import requests


class Stub:
    def __init__(self):
        self.calls = []
        self.last_content_type = None

    def reply(self, method, path):
        if method == 'POST' and path == '/v1.0/bulk':
            return 200, b'{"bulk_id":"example-job"}'
        return 200, json.dumps({'path': path}).encode('utf-8')

    def handle(self, method, target, body, content_type=None):
        parts = urlsplit(target)
        query = parse_qs(parts.query, keep_blank_values=True)
        self.calls.append((method, parts.path, query, body))
        self.last_content_type = content_type
        return self.reply(method, parts.path)

    def send(self, request, **kwargs):
        # Socket-restricted environments can still exercise Requests' prepared URL and body.
        response = requests.Response()
        response.status_code, response._content = self.handle(
            request.method, request.path_url, request.body or b'', request.headers.get('Content-Type')
        )
        return response


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # The request line contains the query string.
        pass

    def handle_request(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        status, data = self.server.stub.handle(
            self.command, self.path, body, self.headers.get('Content-Type')
        )
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = handle_request


@contextmanager
def stub_server():
    stub = Stub()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    except PermissionError:
        stub.base_url = 'http://127.0.0.1/v1.0'
        with patch.object(requests.adapters.HTTPAdapter, 'send', stub.send):
            yield stub
        return

    # Keep loopback traffic local even on machines with a configured HTTP proxy.
    with server, patch('requests.sessions.get_environ_proxies', return_value={}):
        server.stub = stub
        stub.base_url = f'http://127.0.0.1:{server.server_port}/v1.0'
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield stub
        finally:
            server.shutdown()
            thread.join()
