"""GHSA-pcg2-g6cj-q92c / CVE-2026-116577. Closed when a header line that starts
with whitespace is refused instead of being folded into the previous header."""


def check():
    from tornado.httputil import HTTPHeaders, HTTPInputError

    plain = HTTPHeaders.parse("X-Dummy: one\r\nX-Other: two\r\n")
    control = plain["X-Dummy"] == "one" and plain["X-Other"] == "two"

    # A header block made of short continuation lines, the shape the fix rejects.
    folded = "X-Dummy: one\r\n" + " more\r\n" * 20
    try:
        HTTPHeaders.parse(folded)
    except HTTPInputError:
        return {
            "control": control,
            "state": "closed",
            "saw": "A header line that starts with a space was refused.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "A header line that starts with a space was accepted and joined onto the header above it.",
    }
