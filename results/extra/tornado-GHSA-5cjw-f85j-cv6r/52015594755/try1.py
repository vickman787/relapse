"""GHSA-5cjw-f85j-cv6r / CVE-2026-126347. Closed when a path with three or more
leading slashes is refused instead of turned into a redirect.

The server runs inside the sealed container, on loopback only.
"""


def check():
    import http.client
    import socket
    import threading
    import time

    from tornado.httpserver import HTTPServer
    from tornado.ioloop import IOLoop
    from tornado.web import Application, RemoveSlashHandler

    app = Application([(r"/+rem.*", RemoveSlashHandler)])

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    port = sock.getsockname()[1]

    def serve():
        loop = IOLoop()
        loop.make_current()
        HTTPServer(app).add_socket(sock)
        loop.start()

    threading.Thread(target=serve, daemon=True).start()
    for _ in range(200):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            break
        except OSError:
            time.sleep(0.05)

    def get(path):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        conn.request("GET", path)
        response = conn.getresponse()
        code, location = response.status, response.getheader("Location")
        response.read()
        conn.close()
        return code, location

    code, location = get("/rem/x/")
    control = code == 301 and location == "/rem/x"

    code, location = get("///127.0.0.1/x/")
    if code == 403:
        return {
            "control": control,
            "state": "closed",
            "saw": "The path with three starting slashes was refused.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The path with three starting slashes was sent as a redirect elsewhere.",
    }
