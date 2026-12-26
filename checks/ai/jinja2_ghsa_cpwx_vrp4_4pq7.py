"""GHSA-cpwx-vrp4-4pq7 / CVE-2025-27516. Closed when the attr filter respects sandbox rules."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    # Control: normal sandboxed template works.
    control = env.from_string("{{ 1 + 2 }}").render() == "3"

    # The |attr filter should go through the sandbox's attribute check.
    # If it does, accessing a dunder attribute on a string is blocked.
    # If it does not (vulnerable), the attribute is returned successfully.
    tmpl = env.from_string('{{ "dummy"|attr("__class__") }}')
    result = tmpl.render()

    if result == "Undefined":
        return {
            "control": control,
            "state": "closed",
            "saw": "The attr filter blocked access to a restricted attribute.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "The attr filter allowed access to a restricted attribute.",
    }
