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
    control = requests.Session().get(f"http://127.0.0.1:{server.server_port}/").status_code == 200
    server.shutdown()

    result = requests.Session().rebuild_proxies(
        "https://127.0.0.1",
        {"https": "http://user:pass@127.0.0.1:1"},
    )
    if "Proxy-Authorization" in result.get("headers", {}):
        return {"control": control, "state": "open", "saw": "The proxy credential header was added for a secure destination."}
    return {"control": control, "state": "closed", "saw": "The proxy credential header was not added for a secure destination."}
