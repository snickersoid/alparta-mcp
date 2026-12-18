"""Mock REST API for testing MCP without the live API: keys ak_test_free (VIN -> 402), ak_test_paid, ak_test_limit (429)."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, urllib.parse
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, obj, hdr=None):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header('content-type', 'application/json')
        for k, v in (hdr or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        key = (self.headers.get('authorization') or '')[7:]
        p = urllib.parse.urlparse(self.path).path
        if key not in ('ak_test_free', 'ak_test_paid', 'ak_test_limit'): return self.send(401, {'error': 'bad key'})
        if key == 'ak_test_limit': return self.send(429, {'error': {'message': 'daily quota exceeded'}}, {'Retry-After': '3600'})
        if p.startswith('/v1/vin/'):
            if key == 'ak_test_free': return self.send(402, {'error': {'message': 'insufficient balance'}})
            return self.send(200, {'vin': p.split('/')[-1], 'make': 'TOYOTA', 'model': 'Camry', 'year': 2018})
        if p == '/v1/usage': return self.send(200, {'plan': 'free', 'remaining_today': 49})
        return self.send(200, {'path': p, 'query': self.path.split('?', 1)[-1], 'items': []})
HTTPServer(('127.0.0.1', 3599), H).serve_forever()
