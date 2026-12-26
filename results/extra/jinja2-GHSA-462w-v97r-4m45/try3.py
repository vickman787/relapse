"""GHSA-462w-v97r-4m45 / CVE-2019-10906. Closed when format_map is routed through the sandbox."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    control = (
        env.from_string("{{ '{name}'.format_map(d) }}").render(d={"name": "dummy"})
        == "dummy"
    )

    try:
        env.from_string("{{ '{missing}'.format_map(d) }}").render(d={})
    except KeyError:
        return {
            "control": control,
            "state": "open",
            "saw": "format_map ran without the protection and failed on a missing key.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "format_map went through the protection and handled the missing key.",
    }
