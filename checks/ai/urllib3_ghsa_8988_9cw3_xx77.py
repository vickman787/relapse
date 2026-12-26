"""GHSA-8988-9cw3-xx77 / CVE-2026-97687. Closed when the proxy's TLS trust
settings stay separate from the target server's."""


def check():
    import socket
    import ssl
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    plain = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=plain.serve_forever, daemon=True).start()

    manager = urllib3.ProxyManager(f"http://127.0.0.1:{plain.server_port}/")
    control = manager.request("GET", f"http://127.0.0.1:{plain.server_port}/").status == 200

    # A stand-in for an HTTPS proxy: it accepts a connection and hangs up,
    # so the TLS handshake cannot finish. Only the local trust settings are
    # inspected afterwards.
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(5)

    def accept_and_hang_up():
        while True:
            try:
                peer, _ = listener.accept()
            except OSError:
                return
            peer.close()

    threading.Thread(target=accept_and_hang_up, daemon=True).start()

    proxy_context = ssl.create_default_context()
    target_context = ssl.create_default_context()
    before = proxy_context.verify_mode

    proxy_manager = urllib3.ProxyManager(
        f"https://127.0.0.1:{listener.server_port}/",
        proxy_ssl_context=proxy_context,
        ssl_context=target_context,
        cert_reqs="CERT_NONE",
    )
    try:
        proxy_manager.request("GET", "https://dummy.invalid/")
    except urllib3.exceptions.HTTPError:
        pass

    listener.close()
    plain.shutdown()

    if proxy_context.verify_mode != before:
        return {
            "control": control,
            "state": "open",
            "saw": "The proxy's trust settings were changed by the target's settings.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "The proxy's trust settings were left alone.",
    }
