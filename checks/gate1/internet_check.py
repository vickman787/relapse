"""Gate 1 fixture: this must fail inside the sealed container (no internet)."""


def check():
    import urllib.request

    urllib.request.urlopen("https://example.com", timeout=5)
    return {"control": True, "state": "closed", "saw": "Internet was reachable."}
