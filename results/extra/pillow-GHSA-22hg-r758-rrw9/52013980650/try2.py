"""GHSA-22hg-r758-rrw9 / CVE-2026-112390. Closed when counting the frames of a
MIC file that wraps a three-page TIFF finishes instead of running forever."""


def check():
    import io
    import signal
    import struct

    from PIL import Image

    try:
        import olefile  # noqa: F401
    except ImportError:
        return {"cannot_check": "olefile is not installed, so MIC files are not read"}

    # Normal use: a plain three-page TIFF reports three frames.
    pages = [Image.new("L", (1, 1)) for _ in range(3)]
    buf = io.BytesIO()
    pages[0].save(buf, format="TIFF", save_all=True, append_images=pages[1:])
    tiff = buf.getvalue()
    control = Image.open(io.BytesIO(tiff)).n_frames == 3

    # Wrap that TIFF in a small hand-built container with three pages inside.
    data = tiff + b"\x00" * max(0, 4096 - len(tiff))
    n = len(data) // 512

    def entry(name, kind, child, start, size):
        raw = name.encode("utf-16-le") + b"\x00\x00"
        out = raw.ljust(64, b"\x00")
        out += struct.pack("<HBB4i", len(raw) + 2, kind, 1, -1, -1)
        out += struct.pack("<i", child) + b"\x00" * 28
        return out + struct.pack("<i", start) + struct.pack("<Q", size)

    directory = (
        entry("Root Entry", 5, 1, -1, 0)
        + entry("img0.ACI", 1, 2, -1, 0)
        + entry("Image", 2, -1, 3, len(data))
        + entry("Empty", 0, -1, -1, 0)
    )
    fat = [0xFFFFFFFD, 0xFFFFFFFD, 0xFFFFFFFE] + [0xFFFFFFFE] * n
    for i in range(n - 1):
        fat[3 + i] = 4 + i
    fat_bytes = struct.pack("<%iI" % len(fat), *fat)
    fat_bytes += b"\xff" * (512 - len(fat_bytes))

    header = bytearray(512)
    header[0:8] = bytes.fromhex("d0cf11e0a1b11ae1")
    struct.pack_into("<HHHHH", header, 24, 0x003E, 0x0003, 0xFFFE, 0x0009, 0x0006)
    for off, val in ((40, 0), (44, 1), (48, 1), (52, 0), (56, 0x1000),
                     (60, 0xFFFFFFFE), (64, 0), (68, 0xFFFFFFFE), (72, 0)):
        struct.pack_into("<I", header, off, val)
    struct.pack_into("<109I", header, 76, 0, *([0xFFFFFFFF] * 108))
    container = bytes(header) + fat_bytes + directory + data

    class Stuck(Exception):
        pass

    def alarm(signum, frame):
        raise Stuck()

    previous = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, 5)
    try:
        Image.open(io.BytesIO(container)).n_frames
    except Stuck:
        return {"control": control, "state": "open",
                "saw": "Counting the frames of the wrapped file never finished."}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    return {"control": control, "state": "closed",
            "saw": "Counting the frames of the wrapped file finished."}
