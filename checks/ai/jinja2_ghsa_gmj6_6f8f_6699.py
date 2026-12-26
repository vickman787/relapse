"""GHSA-gmj6-6f8f-6699 / CVE-2024-56201. Closed when a template name that
contains braces is reported back unchanged in the error message."""


def check():
    from jinja2 import DictLoader, Environment
    from jinja2.exceptions import TemplateAssertionError

    env = Environment(
        loader=DictLoader(
            {
                "plain.html": "plain text",
                "ok.html": "{% set value = 1 %}{% export value %}",
                "main.html": "{% import 'ok.html' as p %}{{ p.value }}",
                "dummy{1}.html": "{% import 'plain.html' as missing %}",
            }
        )
    )

    control = env.get_template("plain.html").render() == "plain text"
    control = control and env.get_template("main.html").render() == "1"

    message = ""
    try:
        env.get_template("dummy{1}.html").render()
    except TemplateAssertionError as exc:
        message = str(exc)

    if "dummy{1}.html" in message:
        return {
            "control": control,
            "state": "closed",
            "saw": "The file name was shown exactly as it was written.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The file name was changed when it was shown.",
    }
