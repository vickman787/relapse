def check():
    import subprocess
    import sys
    import textwrap

    child = textwrap.dedent(
        """
        import datetime

        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives.serialization import pkcs12
        from cryptography.x509.oid import NameOID

        def make():
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "dummy")])
            now = datetime.datetime(2030, 1, 1)
            cert = (
                x509.CertificateBuilder()
                .subject_name(name)
                .issuer_name(name)
                .public_key(key.public_key())
                .serial_number(1)
                .not_valid_before(now)
                .not_valid_after(now + datetime.timedelta(days=1))
                .sign(key, hashes.SHA256())
            )
            return key, cert

        key, cert = make()
        pkcs12.serialize_key_and_certificates(
            b"dummy", key, cert, None, serialization.BestAvailableEncryption(b"dummy")
        )
        print("CONTROL", flush=True)
        encryption = (
            serialization.PrivateFormat.PKCS12.encryption_builder()
            .best_available()
            .hmac_hash(hashes.SHA256())
            .build()
        )
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        try:
            pkcs12.serialize_key_and_certificates(
                b"dummy", other_key, cert, None, encryption
            )
        except ValueError:
            print("CLOSED", flush=True)
        else:
            print("OPEN", flush=True)
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", child], capture_output=True, text=True, timeout=60
    )
    out = proc.stdout
    control = "CONTROL" in out
    if "CLOSED" in out:
        return {
            "control": control,
            "state": "closed",
            "saw": "The mismatched certificate and private key were refused.",
        }
    if control and proc.returncode != 0:
        return {
            "control": control,
            "state": "open",
            "saw": "The mismatched certificate and private key crashed the process.",
        }
    if "OPEN" in out:
        return {
            "control": control,
            "state": "open",
            "saw": "The mismatched certificate and private key were accepted.",
        }
    raise RuntimeError("probe did not produce a result")
