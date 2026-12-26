"""GHSA-gmj6-6f8f-6699 / CVE-2024-56201. Closed when braces inside a template
name stay plain text instead of being run as part of the prepared template."""


def check():
    from jinja2 import DictLoader, Environment, TemplateError

    env = Environment(loader=DictLoader({"helper": "{% set value = 1 %}"}))
    control = env.from_string("Hi {{ who }}").render(who="friend") == "Hi friend"

    source = '{% from "helper" import not_there %}'

    # A name with an unfinished brace pair. If the name is pasted straight
    # into the prepared template, preparing it falls apart.
    try:
        env.from_string(source, template_name="{1000+1.html")
    except SyntaxError:
        return {
            "control": control,
            "state": "open",
            "saw": "The odd name stopped the template from being prepared.",
        }

    # A name holding a simple sum. If the name is run, the answer shows up.
    template = env.from_string(source, template_name="{1000+1}.html")
    text = ""
    try:
        template.render()
    except TemplateError as exc:
        text = str(exc)

    if "1001" in text:
        return {
            "control": control,
            "state": "open",
            "saw": "The sum written in the name was worked out and shown.",
        }
    if "{1000+1}" in text:
        return {
            "control": control,
            "state": "closed",
            "saw": "The braces in the name were shown as plain text.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "The odd name changed nothing about how the template was prepared.",
    }
