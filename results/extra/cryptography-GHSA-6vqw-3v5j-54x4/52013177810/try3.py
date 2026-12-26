"""GHSA-6vqw-3v5j-54x4 / CVE-2024-26130. Closed when a mismatched key and
certificate with an hmac_hash override raise ValueError instead of crashing.

The probe runs in a forked child because the unprotected version crashes.
"""


def check():
    import datetime
    import os

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "dummy")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    encryption = (
        pkcs12.PrivateFormat.PKCS12.encryption_builder()
        .hmac_hash(hashes.SHA256())
        .build(passphrase=b"dummy")
    )

    data = pkcs12.serialize_key_and_certificates(
        name=b"dummy",
        key=key,
        cert=cert,
        additional_certificates=None,
        additional_keys=None,
        encryption_algorithm=encryption,
    )
    control = isinstance(data, bytes)

    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        try:
            pkcs12.serialize_key_and_certificates(
                name=b"dummy",
                key=other,
                cert=cert,
                additional_certificates=None,
                additional_keys=None,
                encryption_algorithm=encryption,
            )
            os.write(write_fd, b"o")
        except ValueError:
            os.write(write_fd, b"c")
        os.close(write_fd)
        os._exit(0)

    os.close(write_fd)
    result = os.read(read_fd, 1)
    os.close(read_fd)
    os.waitpid(pid, 0)

    if result == b"c":
        state, saw = "closed", "The mismatched certificate and key were refused."
    elif result == b"o":
        state, saw = "open", "The mismatched certificate and key were accepted."
    else:
        state, saw = "open", "The mismatched certificate and key crashed the process."
    return {"control": control, "state": state, "saw": saw}
