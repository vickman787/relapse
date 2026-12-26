"""GHSA-cpwx-vrp4-4pq7 / CVE-2025-27516. Closed when the attr filter
respects sandbox attribute checks instead of using raw getattr."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    # Control: normal sandboxed template rendering works.
    control = env.from_string("{{ 1 + 2 }}").render() == "3"

    # Probe: use |attr to reach a dunder attribute that the sandbox
    # should block.  In the vulnerable version do_attr calls raw
    # getattr() and returns the value without sandbox checks.
    # In the fixed version do_attr goes through env.getattr() which
    # enforces is_safe_attribute, so the result is undefined.
    result = env.from_string('{{ "x"|attr("__class__") }}').render()

    if result == "":
        # Undefined rendered as empty string — sandbox blocked it.
        return {
            "control": control,
            "state": "closed",
            "saw": "The attr filter was blocked from reaching a dunder attribute.",
        }

    return {
        "control": control,
        "state": "open",
        "saw": "The attr filter was able to reach a dunder attribute.",
    }
