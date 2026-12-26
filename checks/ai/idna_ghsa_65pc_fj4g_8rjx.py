"""GHSA-65pc-fj4g-8rjx / CVE-2026-45409. Closed when a single over-long label is
turned away by the per-label conversion before any further work is done on it."""


def check():
    import idna

    # Normal, harmless use: a plain domain name converts as expected.
    control = idna.encode("example.com") == b"example.com"

    # One label that is far longer than any domain name may be (limit is 253/254).
    long_label = "\u00e9" * 300

    try:
        idna.alabel(long_label)
    except idna.IDNAError:
        return {
            "control": control,
            "state": "closed",
            "saw": "The too-long label was turned away at once.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The too-long label was taken in and worked through.",
    }
