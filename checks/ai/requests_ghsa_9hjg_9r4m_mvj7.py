"""GHSA-9hjg-9r4m-mvj7 / CVE-2024-47081. Closed when a crafted address does not
carry the password stored for a different name over to the real host.

A tiny server on 127.0.0.1 records the login it is given. A temporary file holds
two made-up entries.
"""

import base64
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


def check():
    import requests

    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen["auth"] = self.headers.get("Authorization")
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_port

    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "w") as handle:
        handle.write("machine 127.0.0.1 login controluser password dummycontrol\n")
        handle.write("machine dummy.example login dummyuser password dummysecret\n")

    plain = "Basic " + base64.b64encode(b"controluser:dummycontrol").decode("ascii")
    secret = "Basic " + base64.b64encode(b"dummyuser:dummysecret").decode("ascii")

    previous = os.environ.get("NETRC")
    os.environ["NETRC"] = path
    try:
        session = requests.Session()
        session.get(f"http://127.0.0.1:{port}/")
        control = seen.get("auth") == plain
        seen.clear()
        session.get(f"http://dummy.example:80@127.0.0.1:{port}/")
        sent = seen.get("auth") == secret
    finally:
        if previous is None:
            os.environ.pop("NETRC", None)
        else:
            os.environ["NETRC"] = previous
        os.unlink(path)
        server.shutdown()
        server.server_close()

    if sent:
        return {
            "control": control,
            "state": "open",
            "saw": "The password kept for another name was sent to the server.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "The stored password was not sent for the crafted address.",
    }
