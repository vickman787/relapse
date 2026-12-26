"""GHSA-87hc-h4r5-73f7 / CVE-2026-21860. Closed when a Windows device name with a
compound extension is refused by safe_join.

The device-name rule only runs when the operating system reports itself as
Windows, so the check briefly reports that name and puts the real one back.
"""


def check():
    import os

    from werkzeug.security import safe_join

    # Normal, harmless use: a plain file name under a plain directory.
    control = safe_join("static", "dummy.txt") == os.path.join("static", "dummy.txt")

    real_name = os.name
    os.name = "nt"
    try:
        result = safe_join("static", "CON.txt.html")
    finally:
        os.name = real_name

    if result is None:
        return {
            "control": control,
            "state": "closed",
            "saw": "A file name that looks like a Windows device was refused.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "A file name that looks like a Windows device was accepted.",
    }
