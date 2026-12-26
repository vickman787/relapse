"""GHSA-vxq7-64xx-v4gw / CVE-2026-97689. Closed when an oversized chunk-size line is refused.

The server runs inside the sealed container, on loopback only.
"""


def check():
    import http.client
    import select
    import socket
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3
    import urllib3.exceptions

    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            if self.path == "/normal":
                self.wfile.write(b"5\r\nhello\r\n0\r\n\r\n")
                self.wfile.flush()
                return
            # A chunk-size line far longer than the 65536 byte limit, with no newline.
            try:
                self.wfile.write(b"a" * 100000)
                self.wfile.flush()
            except OSError:
                seen["gone"] = True
                return
            conn = self.connection
            deadline = time.time() + 5.0
            while time.time() < deadline:
                ready, _, _ = select.select([conn], [], [], 0.1)
                if ready and conn.recv(1, socket.MSG_PEEK) == b"":
                    seen["gone"] = True
                    return
            seen["gone"] = False

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    pool = urllib3.HTTPConnectionPool("127.0.0.1", port=server.server_port)

    with pool.urlopen("GET", "/normal", preload_content=False, retries=False) as response:
        control = response.read() == b"hello"

    try:
        with pool.urlopen("GET", "/long", preload_content=False, retries=False) as response:
            response.read(1)
    except (urllib3.exceptions.HTTPError, http.client.HTTPException):
        pass

    server.shutdown()
    server.server_close()

    if seen.get("gone"):
        return {
            "control": control,
            "state": "closed",
            "saw": "The client gave up on the oversized size line and hung up.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The client kept reading and stored the oversized size line.",
    }
