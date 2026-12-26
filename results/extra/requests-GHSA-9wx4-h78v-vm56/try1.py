"""GHSA-9wx4-h78v-vm56 / CVE-2024-35195. Closed when a later request with verify=True is refused."""


def check():
    import ssl
    import subprocess
    import tempfile
    import os
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import requests

    cert_file = tempfile.NamedTemporaryFile(suffix=".pem", delete=False)
    key_file = tempfile.NamedTemporaryFile(suffix=".pem", delete=False)
    cert_file.close()
    key_file.close()

    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", key_file.name, "-out", cert_file.name,
            "-days", "1", "-nodes", "-subj", "/CN=127.0.0.1",
        ],
        check=True,
        capture_output=True,
    )

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert_file.name, key_file.name)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)

    threading.Thread(target=server.serve_forever, daemon=True).start()

    url = f"https://127.0.0.1:{server.server_port}/"
    session = requests.Session()

    session.get(url, verify=False)
    control = True

    try:
        session.get(url, verify=True)
        result = {
            "control": control,
            "state": "open",
            "saw": "The second request went through without checking the certificate.",
        }
    except requests.exceptions.SSLError:
        result = {
            "control": control,
            "state": "closed",
            "saw": "The second request was refused because the certificate was not trusted.",
        }

    os.unlink(cert_file.name)
    os.unlink(key_file.name)

    return result
