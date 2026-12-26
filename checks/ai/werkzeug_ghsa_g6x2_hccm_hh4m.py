"""GHSA-g6x2-hccm-hh4m / CVE-2026-102598. Closed when a name that is just a
device name with an empty marker after the colon is refused by safe_join."""


def check():
    from werkzeug.utils import safe_join

    control = safe_join("/tmp", "dummy.txt") == "/tmp/dummy.txt"
    result = safe_join("/tmp", "NUL:")

    if result is None:
        return {
            "control": control,
            "state": "closed",
            "saw": "A name that is only a device name with a colon was refused.",
        }

    return {
        "control": control,
        "state": "open",
        "saw": "A name that is only a device name with a colon was accepted.",
    }
