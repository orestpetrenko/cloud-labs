"""Локальний приймач для перевірки емулятора без хмари.

Перевіряє x-api-key, розбирає JSON і відповідає 202 з ідентифікатором.
"""
import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_KEY = os.getenv("API_KEY", "local-test-key")
received = 0


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        global received
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))

        if self.headers.get("x-api-key") != API_KEY:
            return self._reply(401, {"error": "invalid api key"})
        try:
            message = json.loads(body)
        except json.JSONDecodeError:
            return self._reply(400, {"error": "invalid json"})

        received += 1
        if received % 50 == 0:
            print(f"отримано {received}, останнє: {message}", flush=True)
        self._reply(202, {"message_id": str(uuid.uuid4())})

    def _reply(self, code, payload):
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass  # не засмічуємо консоль кожним запитом


print("Локальний приймач слухає http://0.0.0.0:8080", flush=True)
ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()