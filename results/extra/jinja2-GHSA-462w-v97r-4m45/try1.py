"""GHSA-462w-v97r-4m45 / CVE-2019-10906. Closed when format_map cannot reach blocked attributes."""


def check():
    from jinja2 import SecurityError
    from jinja2.sandbox import SandboxedEnvironment

    env = SandboxedEnvironment()
    control = env.from_string("{{ '{0}'.format_map({'0': 'dummy'}) }}").render() == 'dummy'
    probe = env.from_string("{{ '{0.__class__.__name__}'.format_map({'0': 'dummy'}) }}")
    try:
        probe.render()
    except SecurityError:
        return {"control": control, "state": "closed", "saw": "The sandbox refused the format_map attribute access."}
    return {"control": control, "state": "open", "saw": "The format_map attribute access was allowed."}
