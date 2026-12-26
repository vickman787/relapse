"""GHSA-gh4c-6fx4-qh6g / CVE-2026-97688. Closed when trailing bytes after a
Deflate stream in a chunked response do not cause an infinite loop."""


def check():
    import zlib
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, HTTPServer

    import urllib3

    # Build a valid deflate stream followed by trailing garbage bytes.
    payload = b"dummy" * 200
    compressed = zlib.compress(payload)
    trailing = b"\x00" * 50

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Encoding", "deflate")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            # Send the compressed data as one chunk, trailing bytes as another.
            for chunk in (compressed, trailing):
                self.wfile.write(b"%x\r\n" % len(chunk))
                self.wfile.write(chunk)
                self.wfile.write(b"\r\n")
            self.wfile.write(b"0\r\n\r\n")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    # Control: a normal deflate response (no trailing bytes) streams fine.
    class GoodHandler(Handler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Encoding", "deflate")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            chunk = compressed
            self.wfile.write(b"%x\r\n" % len(chunk))
            self.wfile.write(chunk)
            self.wfile.write(b"\r\n")
            self.wfile.write(b"0\r\n\r\n")

    good_server = HTTPServer(("127.0.0.1", 0), GoodHandler)
    threading.Thread(target=good_server.serve_forever, daemon=True).start()

    pool = urllib3.PoolManager()

    resp = pool.request("GET", f"http://127.0.0.1:{good_server.server_port}/",
                        preload_content=False)
    control = b"".join(resp.stream(amt=64)) == payload
    resp.close()

    # Test: stream the response with trailing bytes, with a timeout.
    resp = pool.request("GET", f"http://127.0.0.1:{server.server_port}/",
                        preload_content=False, timeout=urllib3.Timeout(5))
    done = threading.Event()
    result = []

    def stream_it():
        try:
            result.append(b"".join(resp.stream(amt=64)))
        except Exception:
            result.append(None)
        finally:
            done.set()

    t = threading.Thread(target=stream_it, daemon=True)
    t.start()
    finished = done.wait(timeout=10)
    resp.close()

    if not finished:
        return {"control": control, "state": "open",
                "saw": "Streaming a chunked deflate response with trailing bytes never finished."}

    return {"control": control, "state": "closed",
            "saw": "Streaming a chunked deflate response with trailing bytes completed."}
