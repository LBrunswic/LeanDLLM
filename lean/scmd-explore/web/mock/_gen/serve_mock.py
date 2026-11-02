"""Serve web/ the way the Lean server does (GET / -> index.html, /static/* -> web/*) for testing
the SPA in mock mode:  python3 -I serve_mock.py [port]  then open http://127.0.0.1:<port>/?mock=1
Binds 127.0.0.1 only. No /api: use ?mock=1."""
import http.server, os, sys

WEB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml"}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path in ("/", "/index.html"):
            f = os.path.join(WEB, "index.html")
        elif path.startswith("/static/"):
            f = os.path.normpath(os.path.join(WEB, path[len("/static/"):]))
            if not f.startswith(WEB):
                return self.send_error(403)
        else:
            body = b'{"error":"no API in the mock server: use ?mock=1"}'
            self.send_response(404); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        if not os.path.isfile(f):
            return self.send_error(404)
        data = open(f, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(os.path.splitext(f)[1], "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
    http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
