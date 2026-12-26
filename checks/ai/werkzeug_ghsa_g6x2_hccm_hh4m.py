"""GHSA-g6x2-hccm-hh4m / CVE-2026-102598. Closed when safe_join refuses an empty Windows device marker."""


def check():
    import os

    from werkzeug.security import safe_join

    control = safe_join("dummy", "file.txt") == os.path.join("dummy", "file.txt")
    old_name = os.name
    os.name = "nt"
    try:
        joined = safe_join("dummy", "NUL:")
    finally:
        os.name = old_name
    if joined is None:
        return {"control": control, "state": "closed", "saw": "A file name ending with a colon was refused."}
    return {"control": control, "state": "open", "saw": "A file name ending with a colon was accepted."}
