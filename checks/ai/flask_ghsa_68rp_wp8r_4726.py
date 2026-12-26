"""GHSA-68rp-wp8r-4726 / CVE-2026-27205. Closed when checking a key with 'in' adds Vary: Cookie."""


def check():
    from flask import Flask, session

    app = Flask(__name__)
    app.secret_key = "dummy"

    @app.route("/")
    def index():
        return "dummy" in session

    @app.route("/get")
    def get_route():
        return str(session.get("dummy"))

    client = app.test_client()

    r_get = client.get("/get")
    control = r_get.status_code == 200 and "cookie" in r_get.headers.get("Vary", "").lower()

    r_in = client.get("/")
    vary = r_in.headers.get("Vary", "").lower()
    if "cookie" in vary:
        return {
            "control": control,
            "state": "closed",
            "saw": "Checking for a key in the session added the Vary: Cookie header.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "Checking for a key in the session did not add the Vary: Cookie header.",
    }
