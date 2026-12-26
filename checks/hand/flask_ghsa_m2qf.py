"""GHSA-m2qf-hxjv-5gpq / CVE-2023-30861. Closed when a refreshed session cookie sends Vary: Cookie."""


def check():
    from flask import Flask, session

    app = Flask("dummy")
    app.secret_key = "dummy"

    @app.get("/start")
    def start():
        session.permanent = True
        session["name"] = "dummy"
        return "ok"

    @app.get("/page")
    def page():
        return "ok"

    client = app.test_client()
    client.get("/start")
    reply = client.get("/page")
    control = reply.status_code == 200 and "Set-Cookie" in reply.headers
    if "Cookie" in reply.headers.get("Vary", ""):
        return {"control": control, "state": "closed", "saw": "The reply told caches to keep visitors apart."}
    return {"control": control, "state": "open", "saw": "The reply did not tell caches to keep visitors apart."}
