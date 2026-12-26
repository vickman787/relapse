"""GHSA-vxq7-64xx-v4gw / CVE-2026-97689. Closed when a chunk-size line that never
ends is refused instead of being buffered without limit."""


def check():
    import socket
    import threading
    import time

    import urllib3

    def answer(conn):
        with conn:
            head = b""
            while b"\r\n\r\n" not in head:
                piece = conn.recv(4096)
                if not piece:
                    return
                head += piece
            if b" /ok " in head:
                conn.sendall(
                    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                    b"5\r\nhello\r\n0\r\n\r\n"
                )
            else:
                conn.sendall(
                    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                    + b"a" * 70000
                )
                time.sleep(15)

    def serve(sock):
        while True:
            try:
                conn, _ = sock.accept()
            except OSError:
                return
            threading.Thread(target=answer, args=(conn,), daemon=True).start()

    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(5)
    threading.Thread(target=serve, args=(server,), daemon=True).start()
    base = f"http://127.0.0.1:{server.getsockname()[1]}"

    pool = urllib3.PoolManager()
    control = pool.request("GET", base + "/ok", preload_content=False).read() == b"hello"

    try:
        pool.request("GET", base + "/long", preload_content=False, timeout=3.0).read(1)
    except TimeoutError:
        return {
            "control": control,
            "state": "open",
            "saw": "The client kept waiting for the rest of a very long size line.",
        }
    except Exception:
        return {
            "control": control,
            "state": "closed",
            "saw": "A size line longer than the limit was refused right away.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "A very long size line was accepted.",
    }
