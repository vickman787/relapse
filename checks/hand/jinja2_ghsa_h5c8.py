"""GHSA-h5c8-rqwp-cp95 / CVE-2024-22195. Closed when a key with a space is refused."""


def check():
    from jinja2 import Environment

    page = Environment(autoescape=True).from_string("<p{{ d|xmlattr }}></p>")
    control = page.render(d={"title": "dummy"}) == '<p title="dummy"></p>'
    try:
        page.render(d={"a b": "dummy"})
    except ValueError:
        return {"control": control, "state": "closed", "saw": "A key with a space was refused."}
    return {"control": control, "state": "open", "saw": "A key with a space was accepted."}
