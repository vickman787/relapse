"""GHSA-8988-9cw3-xx77 / CVE-2026-97687. Closed when the proxy SSL context
keeps its verify_mode after a connection whose target uses CERT_NONE."""


def check():
    import ssl
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3

    # --- control: a plain HTTP request through a local proxy works ---
    received = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            received["path"] = self.path
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    proxy = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=proxy.serve_forever, daemon=True).start()

    pm = urllib3.ProxyManager(f"http://127.0.0.1:{proxy.server_port}/")
    resp = pm.request("GET", "http://127.0.0.1/dummy")
    control = resp.status == 200 and received.get("path") == "/dummy"

    # --- test: does target cert_reqs=CERT_NONE mutate the proxy context? ---
    proxy_ctx = ssl.create_default_context()
    original_verify = proxy_ctx.verify_mode

    # A proxy_ssl_context that requires verification (the default).
    # The target is configured with CERT_NONE (no verification).
    # If the bug is present, the proxy context's verify_mode is changed
    # in place to CERT_NONE.
    pool = urllib3.HTTPSConnectionPool(
        "127.0.0.1",
        port=443,
        proxy_config=urllib3.ProxyConfig(
            f"http://127.0.0.1:{proxy.server_port}/",
            proxy_ssl_context=proxy_ctx,
        ),
        cert_reqs="CERT_NONE",
    )

    # Trigger the code path that sets up the TLS connection to the proxy.
    # We expect a connection error (nothing is listening on 443), but the
    # proxy context should not have been mutated regardless.
    try:
        pool.request("GET", "/dummy")
    except OSError:
        pass

    proxy.close()

    if proxy_ctx.verify_mode == original_verify:
        return {
            "control": control,
            "state": "closed",
            "saw": "The proxy SSL context kept its original verification setting.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The proxy SSL context had its verification setting changed.",
    }
