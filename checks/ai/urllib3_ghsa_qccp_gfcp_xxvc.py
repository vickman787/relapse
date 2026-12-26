```python
"""GHSA-qccp-gfcp-xxvc / CVE-2026-44431. Closed when a cookie is not carried on to
another origin by a low-level redirect made through a proxy.

Both servers run inside the sealed container, on loopback only.
"""


def check():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from urllib3 import ProxyManager

    ports = {}
    seen = []

    class Proxy(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            home = f"http://127.0.0.1:{ports['home']}/"
            if self.path.startswith(home + "start"):
                code, body = 200, b"ok"
            elif self.path.startswith(home):
                code, body = 302, b""
            else:
                seen.append(self.headers.get("Cookie"))
                code, body = 200, b"ok"
            self.send_response(code)
            if code == 302:
                self.send_header("Location", f"http://127.0.0.1:{ports['other']}/")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    first = HTTPServer(("127.0.0.1", 0), Proxy)
    second = HTTPServer(("127.0.0.1", 0), Proxy)
    ports["home"], ports["other"] = first.server_port, second.server_port
    for server in (first, second):
        threading.Thread(target=server.serve_forever, daemon=True).start()

    home = f"http://127.0.0.1:{ports['home']}/"
    pool = ProxyManager(home).connection_from_url(home)
    plain = pool.urlopen("GET", home + "start", headers={"Cookie": "dummy=1"})
    control = plain.status == 200 and plain.data == b"ok"

    pool.urlopen("GET", home, headers={"Cookie": "dummy=1"}, assert_same_host=False)

    if any(value is not
