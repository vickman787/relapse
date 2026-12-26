"""GHSA-9wx4-h78v-vm56 / CVE-2024-35195. Closed when a later verified request is refused."""


def check():
    import http.server
    import os
    import ssl
    import subprocess
    import tempfile
    import threading

    import requests

    folder = tempfile.mkdtemp()
    cert_file = os.path.join(folder, "cert.pem")
    key_file = os.path.join(folder, "key.pem")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
         "-keyout", key_file, "-out", cert_file, "-days", "1",
         "-subj", "/CN=127.0.0.1"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_file, key_file)
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    url = f"https://127.0.0.1:{server.server_port}/"
    session = requests.Session()
    control = session.get(url, verify=False).status_code == 200

    try:
        session.get(url, verify=True)
    except requests.exceptions.SSLError:
        return {
            "control": control,
            "state": "closed",
            "saw": "The second request refused the untrusted certificate.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The second request accepted the untrusted certificate.",
    }
