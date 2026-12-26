"""GHSA-24rc-8hj2-v98c / CVE-2026-96638. Closed when a tiny RLE BMP cannot blow up memory."""


def check():
    import io
    import struct
    import tracemalloc

    from PIL import Image

    # Normal, harmless use: a small BMP opens and loads.
    buf = io.BytesIO()
    Image.new("L", (4, 4), 7).save(buf, format="BMP")
    buf.seek(0)
    control = Image.open(buf).load().getpixel((0, 0)) == 7

    # Probe: a tiny RLE8 BMP with one delta escape. The escape asks for far
    # more pixels than the image holds. A safe decoder stops at the image size.
    width, height = 100000, 1
    rle = b"\x00\x02\x00\xff\x00\x00\x00\x01"
    palette = b"\xff\x00\x00\x00\x00\xff\x00\x00"
    file_header = struct.pack(
        "<2sIHHI", b"BM", 14 + 40 + len(palette) + len(rle), 0, 0, 58
    )
    info_header = struct.pack(
        "<IiiHHIIiiII", 40, width, height, 1, 8, 1, 0, 0, 0, 2, 0
    )
    bmp = file_header + info_header + palette + rle

    tracemalloc.start()
    try:
        Image.open(io.BytesIO(bmp)).load()
    finally:
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()

    if peak > 5_000_000:
        return {
            "control": control,
            "state": "open",
            "saw": "A tiny file made the decoder use a lot of memory.",
        }
    return {
        "control": control,
        "state": "closed",
        "saw": "The decoder kept memory small for the tiny file.",
    }
