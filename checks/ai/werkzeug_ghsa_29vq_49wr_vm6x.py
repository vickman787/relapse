def check():
    import os
    from werkzeug.security import safe_join

    old = os.name
    try:
        os.name = "nt"
        control = safe_join("dummy", "dummy.txt") == "dummy/dummy.txt"
        result = safe_join("dummy", "folder/NUL")
    finally:
        os.name = old

    if result is None:
        return {"control": control, "state": "closed", "saw": "A path with a special Windows name was refused."}
    return {"control": control, "state": "open", "saw": "A path with a special Windows name was accepted."}
