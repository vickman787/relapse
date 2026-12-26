"""GHSA-h75v-3vvj-5mfj / CVE-2024-34064. Closed when a key with an equals sign is refused."""


def check():
    from jinja2 import Environment

    page = Environment(autoescape=True).from_string("<p{{ d|xmlattr }}></p>")
    control = page.render(d={"title": "dummy"}) == '<p title="dummy"></p>'
    try:
        page.render(d={"a=b": "dummy"})
    except ValueError:
        return {"control": control, "state": "closed", "saw": "A key with an equals sign was refused."}
    return {"control": control, "state": "open", "saw": "A key with an equals sign was accepted."}
