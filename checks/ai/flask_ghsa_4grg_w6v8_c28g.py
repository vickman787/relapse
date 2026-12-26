"""GHSA-4grg-w6v8-c28g / CVE-2025-47278. Closed when a new session is signed with the current key, not a fallback key."""


def check():
    from flask import Flask, session
    from flask.sessions import SecureCookieSessionInterface

    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dummy-current-key"
    app.config["SECRET_KEY_FALLBACKS"] = ["dummy-old-key"]

    signer = SecureCookieSessionInterface()
    with app.test_request_context("/"):
        session["dummy"] = "value"
        signed = signer.dump_session(session)

    # Normal, harmless use: the same app reads back what it just wrote.
    with app.test_request_context("/", headers={"Cookie": f"session={signed}"}):
        control = session.get("dummy") == "value"

    # A reader that only knows the current key should be able to read it.
    reader = Flask(__name__)
    reader.config["SECRET_KEY"] = "dummy-current-key"
    with reader.test_request_context("/", headers={"Cookie": f"session={signed}"}):
        read = session.get("dummy")

    if read == "value":
        return {
            "control": control,
            "state": "closed",
            "saw": "The saved page was signed with the newest key.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The saved page was signed with an old key instead of the newest one.",
    }
