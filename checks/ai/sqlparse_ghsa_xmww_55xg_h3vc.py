"""GHSA-xmww-55xg-h3vc / CVE-2026-112307. Closed when a $ in the query is
written with a backslash in front of it in the generated PHP snippet."""


def check():
    import sqlparse

    plain = sqlparse.format("SELECT id FROM dummy_table", output_format="php")
    control = "dummy_table" in plain

    probe = sqlparse.format(
        "SELECT id FROM dummy_table WHERE tok = '$DB_PASSWORD'",
        output_format="php",
    )
    if "\\$DB_PASSWORD" in probe:
        return {
            "control": control,
            "state": "closed",
            "saw": "The dollar sign was written with a backslash in front of it.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The dollar sign was written as-is, so PHP would read it as a variable.",
    }
