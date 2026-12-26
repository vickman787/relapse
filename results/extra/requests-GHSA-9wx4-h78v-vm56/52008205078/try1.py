"""GHSA-9wx4-h78v-vm56 / CVE-2024-35195. Closed when a second request with verify=True is refused after a first with verify=False."""


def check():
    import ssl
    import subprocess
    import tempfile
    import threading
    import os
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import requests

    tmpdir = tempfile.mkdtemp()
    cert_file = os.path.join(tmpdir, "cert.pem")
    key_file = os.path.join(tmpdir, "key.pem")

    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", key_file, "-out", cert_file,
            "-days", "1", "-nodes",
            "-subj", "/CN=127.0.0.1",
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
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_file, key_file)
    server.socket = context.wrap_socket(server.socket, server_side=True)

    threading.Thread(target=server.serve_forever, daemon=True).start()

    url = f"https://127.0.0.1:{server.server_port}/"
    session = requests.Session()

    session.get(url, verify=False)
    control = True

    try:
        session.get(url, verify=True)
        return {
            "control": control,
            "state": "open",
            "saw": "The second request was allowed even though the certificate is not trusted.",
        }
    except requests.exceptions.SSLError:
        return {
            "control": control,
            "state": "closed",
            "saw": "The second request was refused because the certificate is not trusted.",
        }
