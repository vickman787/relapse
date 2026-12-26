import http.client
import socket
import threading
import time

from tornado.httpserver import HTTPServer
from tornado.ioloop import IOLoop
from tornado.web import Application, RedirectHandler


def check():
    app = Application([
        (r"/old", RedirectHandler, {"url": "/new", "permanent": True}),
        (r"/any/(.*)", RedirectHandler, {"url": "{0}", "permanent": True}),
    ])
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()

    def serve():
        loop = IOLoop.current()
        server = HTTPServer(app)
        server.listen(port)
        loop.start()

    threading.Thread(target=serve, daemon=True).start()

    def get(path):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", path)
        r = conn.getresponse()
        r.read()
        loc = r.getheader("Location")
        conn.close()
        return r.status, loc

    for _ in range(100):
        try:
            status, loc = get("/old")
            break
        except ConnectionRefusedError:
            time.sleep(0.05)
    else:
        raise RuntimeError("server did not start")

    control = status == 301 and loc == "/new"
    status, loc = get("/any////127.0.0.1/")
    if status == 400:
        return {"control": control, "state": "closed", "saw": "The redirect with many slashes was refused."}
    return {"control": control, "state": "open", "saw": "The redirect with many slashes was accepted."}
