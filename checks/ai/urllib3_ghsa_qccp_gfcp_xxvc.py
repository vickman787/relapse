def check():
    import socket
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib3 import ProxyManager

    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.endswith("/first"):
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{self.server.other_port}/second")
                self.send_header("Content-Length", "0")
                self.end_headers()
            elif self.path.endswith("/second"):
                seen["second"] = dict(self.headers)
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                seen["plain"] = dict(self.headers)
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    other_port = s.getsockname()[1]
    s.close()
    server.other_port = other_port

    pm = ProxyManager(f"http://127.0.0.1:{server.server_port}")
    r = pm.request("GET", f"http://127.0.0.1:{server.server_port}/plain", headers={"Authorization": "dummy"})
    control = r.status == 200 and "plain" in seen
    seen.clear()

    try:
        pool = pm.connection_from_url(f"http://127.0.0.1:{server.server_port}/first")
        pool.urlopen(
            "GET",
            f"http://127.0.0.1:{server.server_port}/first",
            headers={"Authorization": "dummy", "Cookie": "dummy=1"},
            redirect=True,
            assert_same_host=False,
        )
    finally:
        server.shutdown()
        server.server_close()

    if "second" in seen:
        headers = seen["second"]
        if any(k.lower() in ("authorization", "cookie", "proxy-authorization") for k in headers):
            return {"control": control, "state": "open", "saw": "The sensitive headers were sent to the other origin."}
    return {"control": control, "state": "closed", "saw": "The sensitive headers were not sent to the other origin."}
