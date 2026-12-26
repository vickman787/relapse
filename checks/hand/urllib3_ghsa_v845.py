"""GHSA-v845-jxx5-vc9f / CVE-2023-43804. Closed when a cookie is dropped on a redirect to another host.

Both servers run inside the sealed container, on loopback only.
"""


def check():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3

    first, second = {}, {}

    class Second(BaseHTTPRequestHandler):
        def do_GET(self):
            second["cookie"] = self.headers.get("Cookie")
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    other = HTTPServer(("127.0.0.1", 0), Second)

    class First(Second):
        def do_GET(self):
            first["cookie"] = self.headers.get("Cookie")
            self.send_response(302)
            self.send_header("Location", f"http://localhost:{other.server_port}/")
            self.send_header("Content-Length", "0")
            self.end_headers()

    home = HTTPServer(("127.0.0.1", 0), First)
    for server in (home, other):
        threading.Thread(target=server.serve_forever, daemon=True).start()

    urllib3.PoolManager().request(
        "GET", f"http://127.0.0.1:{home.server_port}/", headers={"Cookie": "dummy=1"}
    )
    control = first.get("cookie") == "dummy=1" and "cookie" in second
    if second.get("cookie") is None:
        return {"control": control, "state": "closed", "saw": "The cookie was not passed to the second host."}
    return {"control": control, "state": "open", "saw": "The cookie was passed to the second host."}
