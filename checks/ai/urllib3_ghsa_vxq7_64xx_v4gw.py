"""GHSA-vxq7-64xx-v4gw / CVE-2026-97689.

Closed when a streaming read refuses a response whose chunk-size line is
far longer than any real one. The server below only talks on loopback and
sends plain dummy bytes.
"""


def check():
    import http.client
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3
    from urllib3.exceptions import HTTPError

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            if self.path == "/long":
                # A chunk-size line of 100000 characters, all dummy zeros.
                self.wfile.write(b"0" * 99999 + b"1\r\n")
                self.wfile.write(b"x\r\n")
            else:
                self.wfile.write(b"3\r\nabc\r\n")
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    pool = urllib3.PoolManager()

    # Normal, harmless streaming use.
    plain = pool.request("GET", base + "/ok", preload_content=False)
    control = b"".join(plain.stream(2)) == b"abc"
    plain.close()

    # The probe: same kind of response, but with an oversized size line.
    try:
        odd = pool.request("GET", base + "/long", preload_content=False)
        body = b"".join(odd.stream())
        odd.close()
    except (HTTPError, http.client.HTTPException, ValueError):
        return {
            "control": control,
            "state": "closed",
            "saw": "The response with the very long size line was refused.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The response with the very long size line was read to the end.",
    }
