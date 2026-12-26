"""GHSA-8988-9cw3-xx77 / CVE-2026-97687. Closed when the proxy's own TLS
settings are left alone while the target server asks for no verification.

Everything runs on loopback inside the sealed container.
"""


def check():
    import socket
    import ssl
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3

    served = []

    class Plain(BaseHTTPRequestHandler):
        def do_GET(self):
            served.append(self.path)
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    plain = HTTPServer(("127.0.0.1", 0), Plain)
    threading.Thread(target=plain.serve_forever, daemon=True).start()

    manager = urllib3.ProxyManager(f"http://127.0.0.1:{plain.server_port}/")
    plain_ok = manager.request("GET", f"http://127.0.0.1:{plain.server_port}/").status == 200
    manager.clear()

    # Stands in for an HTTPS proxy: accepts one connection, then hangs up.
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    tls_port = listener.getsockname()[1]
    listener.settimeout(15)
    touched = []

    def accept_one():
        try:
            conn, _ = listener.accept()
        except OSError:
            return
        touched.append(conn)
        conn.close()

    threading.Thread(target=accept_one, daemon=True).start()

    proxy_context = ssl.create_default_context()
    wanted = proxy_context.verify_mode
    manager = urllib3.ProxyManager(
        f"https://127.0.0.1:{tls_port}/",
        proxy_ssl_context=proxy_context,
        use_forwarding_for_https=True,
        cert_reqs="CERT_NONE",
    )
    try:
        manager.request("GET", f"https://127.0.0.1:{tls_port}/")
    except urllib3.exceptions.HTTPError:
        pass
    manager.clear()
    plain.shutdown()
    listener.close()

    control = plain_ok and bool(touched)
    if proxy_context.verify_mode == wanted:
        return {
            "control": control,
            "state": "closed",
            "saw": "The proxy kept its own rule about checking certificates.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The target server's loose rule was applied to the proxy.",
    }
