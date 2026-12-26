"""GHSA-f9vj-2wh5-fj8j / CVE-2024-49766. Closed when a UNC-style path is refused.

The flaw only shows up where the platform's "is this an absolute path?" test
misses a path that starts with "//". To probe that on any machine, the check
briefly makes that test miss such a path, then asks safe_join() for a file
that lives outside the folder.
"""


def check():
    import os

    from werkzeug.exceptions import NotFound
    from werkzeug.security import safe_join

    control = safe_join("base", "dummy.txt") == os.path.join("base", "dummy.txt")

    real_isabs = os.path.isabs

    def isabs_that_misses_unc(path):
        if isinstance(path, str) and path.startswith("//"):
            return False
        return real_isabs(path)

    os.path.isabs = isabs_that_misses_unc
    try:
        joined = safe_join("base", "//127.0.0.1/share")
    except NotFound:
        return {
            "control": control,
            "state": "closed",
            "saw": "The path pointing outside the folder was refused.",
        }
    finally:
        os.path.isabs = real_isabs

    return {
        "control": control,
        "state": "open",
        "saw": "The path pointing outside the folder was allowed through.",
    }
