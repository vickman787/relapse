"""GHSA-r6ph-v2qm-q3c2 / CVE-2026-26007. Closed when a point that is not part of
the main group of a binary (SECT) curve is refused.

SECT163K1 is y^2 + xy = x^3 + x^2 + 1 over a binary field. The point (0, 1)
sits on that curve (1 = 1) and, because negation sends (x, y) to (x, x + y),
it is its own negative: a point of order two, outside the main group.
"""


def check():
    import warnings

    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.hazmat.primitives.asymmetric.ec import (
        SECP256R1,
        SECT163K1,
        EllipticCurvePublicNumbers,
    )

    # Normal, harmless use: a well known point on a common curve still loads.
    control = (
        EllipticCurvePublicNumbers(
            x=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
            y=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
            curve=SECP256R1(),
        )
        .public_key()
        is not None
    )

    # Probe: dummy coordinates only, no key material, nothing sent anywhere.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            EllipticCurvePublicNumbers(x=0, y=1, curve=SECT163K1()).public_key()
        except (ValueError, UnsupportedAlgorithm):
            return {
                "control": control,
                "state": "closed",
                "saw": "A point outside the main group of the curve was refused.",
            }

    return {
        "control": control,
        "state": "open",
        "saw": "A point outside the main group of the curve was accepted.",
    }
