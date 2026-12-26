"""GHSA-9wx4-h78v-vm56 / CVE-2024-35195. Closed when a later request that asks
for verification still refuses an untrusted certificate on a reused connection.

The TLS server runs inside the sealed container, on loopback only.
"""


def check():
    import os
    import shutil
    import socket
    import ssl
    import subprocess
    import tempfile
    import threading

    import requests

    if shutil.which("openssl") is None:
        return {"cannot_check": "no openssl available to make a test certificate"}

    folder = tempfile.mkdtemp()
    key_path = os.path.join(folder, "key.pem")
    cert_path = os.path.join(folder, "cert.pem")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
         "-subj", "/CN=127.0.0.1", "-keyout", key_path, "-out", cert_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_path, key_path)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(4)
    port = listener.getsockname()[1]

    def serve():
        for _ in range(4):
            try:
                raw, _ = listener.accept()
            except OSError:
                return
            try:
                tls = context.wrap_socket(raw, server_side=True)
            except ssl.SSLError:
                raw.close()
                continue
            with tls:
                while tls.recv(65536):
                    tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")

    threading.Thread(target=serve, daemon=True).start()

    url = f"https://127.0.0.1:{port}/"
    session = requests.Session()
    with session.get(url, verify=False) as first:
        control = first.status_code == 200

    try:
        second = session.get(url, verify=True)
    except requests.exceptions.SSLError:
        return {"control": control, "state": "closed",
                "saw": "The second request refused the untrusted certificate."}
    second.close()
    return {"control": control, "state": "open",
            "saw": "The second request accepted the untrusted certificate."}
