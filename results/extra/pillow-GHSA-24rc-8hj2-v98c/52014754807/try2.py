"""GHSA-24rc-8hj2-v98c / CVE-2026-96638. Closed when a BMP delta escape cannot
make the decoder hold more data than the picture itself needs."""


def check():
    import io
    import struct
    import tracemalloc

    from PIL import Image

    def make_bmp(width, height, pixels):
        palette = bytes(range(256)) * 4
        info = struct.pack(
            "<IiiHHIIiiII", 40, width, height, 1, 8, 1, len(pixels), 0, 0, 256, 0
        )
        head = b"BM" + struct.pack("<IHHI", 54 + len(palette) + len(pixels), 0, 0, 54)
        return io.BytesIO(head + info + palette + pixels)

    # Normal use: a small run-length encoded picture decodes to the right pixels.
    plain = Image.open(make_bmp(8, 1, b"\x04\x41\x04\x42\x00\x00\x00\x01"))
    control = plain.size == (8, 1) and list(plain.getdata()) == [65] * 4 + [66] * 4

    # Probe: a tiny stream holding a single delta escape. The escape asks for
    # many rows worth of filler in a picture that is only one row tall.
    wide = make_bmp(200000, 1, b"\x00\x02\xff\xff\x00\x01")

    tracemalloc.start()
    try:
        Image.open(wide).load()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    if peak > 10 * 1024 * 1024:
        return {
            "control": control,
            "state": "open",
            "saw": "A tiny file made the decoder hold far more data than the picture needs.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "The decoder kept only as much data as the picture needs.",
    }
