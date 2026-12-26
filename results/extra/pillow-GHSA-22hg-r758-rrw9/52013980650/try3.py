```python
"""GHSA-22hg-r758-rrw9 / CVE-2026-112390. Closed when counting the pictures in
a multi-picture MIC container finishes instead of running forever.

The container is built here by hand: a small OLE file whose single stream holds
a TIFF with three chained one-pixel directories.
"""


def check():
    import io, struct, threading

    from PIL import Image

    def make_tiff(count):
        head, size = 8, 114
        out = bytearray(b"II\x2a\x00" + struct.pack("<I", head))
        for i in range(count):
            tags = [(256, 3, 1, 1), (257, 3, 1, 1), (258, 3, 1, 8),
                    (259, 3, 1, 1), (262, 3, 1, 1), (273, 4, 1, head + count * size + i),
                    (277, 3, 1, 1), (278, 3, 1, 1), (279, 4, 1, 1)]
            out += struct.pack("<H", len(tags))
            for tag, kind, num, val in tags:
                out += struct.pack("<HHI", tag, kind, num)
                out += struct.pack("<HH", val, 0) if kind == 3 else struct.pack("<I", val)
            out += struct.pack("<I", head + (i + 1) * size if i + 1 < count else 0)
        out += bytes(range(count))
        return bytes(out)

    def make_container(payload):
        payload += b"\x00" * (-len(payload) % 512)
