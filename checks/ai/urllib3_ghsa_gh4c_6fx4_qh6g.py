"""GHSA-gh4c-6fx4-qh6g / CVE-2026-97688. Closed when a streamed, compressed
response that has leftover bytes after the compressed stream still finishes."""


def check():
    import signal
    import socket
    import threading
    import zlib

    import urllib3

    class Stuck(BaseException):
        pass

    payload = zlib.compress(b"A" * 200) + b"\x00\x00\x00\x00"
    body = b""
    for i in range(0, len(payload), 16):
        part = payload[i : i + 16]
        body += b"%x\r\n" % len(part) + part + b"\r\n"
    body += b"0\r\n\r\n"
    head = (
        b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
        b"Content-Encoding: deflate\r\nTransfer-Encoding: chunked\r\n\r\n"
    )

    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(2)

    def serve():
        for _ in range(2):
            conn, _ = server.accept()
            with conn:
                conn.recv(65536)
                conn.sendall(head + body)

    threading.Thread(target=serve, daemon=True).start()
    pool = urllib3.HTTPConnectionPool("127.0.0.1", server.getsockname()[1])

    def alarm(signum, frame):
        raise Stuck()

    signal.signal(signal.SIGALRM, alarm)
    stage = "control"
    try:
        signal.setitimer(signal.ITIMER_REAL, 10.0)
        control = pool.request("GET", "/").data == b"A" * 200
        stage = "stream"
        response = pool.request("GET", "/", preload_content=False)
        got = b"".join(response.stream(amt=4))
    except Stuck:
        return {
            "control": False,
            "state": "open",
            "saw": "Reading the response in small pieces never finished."
            if stage == "stream"
            else "Reading the response never finished.",
        }
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        server.close()

    if got == b"A" * 200:
        return {
            "control": control,
            "state": "closed",
            "saw": "The response was read in small pieces and finished.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The response came back with the wrong contents.",
    }
