def check():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import requests

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        response = requests.get(f"http://127.0.0.1:{server.server_port}/", timeout=5)
        control = response.status_code == 200
    finally:
        server.shutdown()
        server.server_close()

    session = requests.Session()
    prepared = requests.Request("GET", "https://127.0.0.1").prepare()
    proxies = {"https": "http://dummy:dummy@127.0.0.1:9"}
    rebuilt = session.rebuild_proxies(prepared, proxies)
    if "Proxy-Authorization" in rebuilt.get("https", {}):
        return {"control": control, "state": "open", "saw": "The proxy credentials were added for an HTTPS destination."}
    return {"control": control, "state": "closed", "saw": "The proxy credentials were not added for an HTTPS destination."}
