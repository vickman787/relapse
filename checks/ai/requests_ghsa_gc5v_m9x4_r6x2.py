"""GHSA-gc5v-m9x4-r6x2 / CVE-2026-25645. Closed when each extraction from a zip
lands in a fresh, unpredictable temporary file instead of a fixed, reusable name."""


def check():
    import os
    import shutil
    import tempfile
    import zipfile

    from requests.utils import extract_zipped_paths

    work = tempfile.mkdtemp()
    archive = os.path.join(work, "dummy.zip")
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("dummy_check.txt", "dummy content")

    member = os.path.join(archive, "dummy_check.txt")
    first = extract_zipped_paths(member)
    second = extract_zipped_paths(member)

    control = False
    if os.path.isfile(first):
        with open(first) as handle:
            control = handle.read() == "dummy content"

    for path in {first, second}:
        if os.path.isfile(path):
            os.remove(path)
    shutil.rmtree(work)

    if first == second:
        return {
            "control": control,
            "state": "open",
            "saw": "The same temporary file name was used both times.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "A different temporary file name was used each time.",
    }
