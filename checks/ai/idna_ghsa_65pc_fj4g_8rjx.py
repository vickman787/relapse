"""GHSA-65pc-fj4g-8rjx / CVE-2026-45409. Closed when an overlong label is refused quickly."""


def check():
    import time

    import idna

    control = idna.encode("example.com") == b"example.com"

    payload = "\u0660" * 5000
    start = time.monotonic()
    try:
        idna.alabel(payload)
    except idna.IDNAError:
        elapsed = time.monotonic() - start
        if elapsed < 2.0:
            return {
                "control": control,
                "state": "closed",
                "saw": "The overlong label was refused quickly.",
            }
        return {
            "control": control,
            "state": "open",
            "saw": "The overlong label was only refused after a long delay.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The overlong label was accepted.",
    }
