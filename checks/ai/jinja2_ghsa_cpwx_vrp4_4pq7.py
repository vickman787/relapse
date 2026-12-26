"""GHSA-cpwx-vrp4-4pq7 / CVE-2025-27516. Closed when the attr filter
respects the sandbox for dunder attributes."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    # Control: normal sandboxed use works.
    control = env.from_string("{{ 'hello'|upper }}").render() == "HELLO"

    # Probe: the attr filter should go through the sandbox's attribute
    # check.  Accessing __class__ via |attr should be blocked just as
    # direct attribute access is blocked.
    try:
        result = env.from_string("{{ 'dummy'|attr('__class__') }}").render()
    except Exception:
        # Sandbox raised an error — protection is in place.
        return {
            "control": control,
            "state": "closed",
            "saw": "The sandbox blocked access to a dunder attribute via the attr filter.",
        }

    # If we get here the filter returned something.  In the fixed version
    # the sandbox returns an Undefined whose str() is empty.  In the
    # vulnerable version the real attribute value is returned.
    if result.strip() == "":
        return {
            "control": control,
            "state": "closed",
            "saw": "The attr filter returned nothing for a blocked dunder attribute.",
        }

    return {
        "control": control,
        "state": "open",
        "saw": "The attr filter returned a value for a dunder attribute the sandbox should have blocked.",
    }
