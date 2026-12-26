"""GHSA-q2x7-8rv6-6q7h / CVE-2024-56326. Closed when indirect format is blocked."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    def safe_filter(value, arg):
        return value.format(arg)

    env.filters["safe"] = safe_filter

    # Control: normal sandboxed rendering works.
    control = env.from_string("{{ 1 + 1 }}").render() == "2"

    # Probe: store a string's format method, then call it indirectly
    # through a filter.  The sandbox should refuse this.
    try:
        env.from_string(
            "{% set f = 'dummy'.format %}{{ f|safe('x') }}"
        ).render()
    except Exception:
        return {
            "control": control,
            "state": "closed",
            "saw": "An indirect call to the format method was blocked.",
        }

    return {
        "control": control,
        "state": "open",
        "saw": "An indirect call to the format method was allowed.",
    }
