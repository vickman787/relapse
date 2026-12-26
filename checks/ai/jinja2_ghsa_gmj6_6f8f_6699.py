"""GHSA-gmj6-6f8f-6699 / CVE-2024-56201. Closed when a crafted template filename is escaped in compiled code."""


def check():
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()

    # Control: a normal template renders correctly.
    control = env.from_string("{{ 1 + 1 }}").render() == "2"

    # A filename containing a format-spec escape sequence.
    # In the buggy version the position string is interpolated into an f-string
    # in the compiled source without escaping braces, so the escape is
    # interpreted as a format specifier that can reach arbitrary attributes.
    # In the fixed version braces in the position are doubled before being
    # placed in the f-string, so the escape is treated as literal text.
    evil_name = "{0.__class__.__init__.__globals__[os.system]}"

    try:
        env.from_string("hello", name=evil_name)
    except Exception:
        # The compiler or runtime rejected the filename outright.
        return {
            "control": control,
            "state": "closed",
            "saw": "The template with a crafted filename was rejected.",
        }

    # If compilation succeeded, check whether the escape leaked into the
    # generated source code.  A safe compiler escapes braces so the raw
    # attribute-access pattern never appears in the output.
    code = env.compile("hello", name=evil_name).raw  # type: ignore[attr-defined]
    if "__init__.__globals__" in code:
        return {
            "control": control,
            "state": "open",
            "saw": "The crafted filename was placed into compiled code without escaping.",
        }

    return {
        "control": control,
        "state": "closed",
        "saw": "The crafted filename was escaped in the compiled code.",
    }
