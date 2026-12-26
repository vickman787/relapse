"""GHSA-f9vj-2wh5-fj8j / CVE-2024-49766. Closed when a form field that arrives in
many small pieces is stopped once the pieces add up past the memory limit."""


def check():
    from io import BytesIO

    from werkzeug.exceptions import RequestEntityTooLarge
    from werkzeug.formparser import MultiPartParser

    boundary = "dummyboundary"
    limit = 200
    head = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="dummy"\r\n\r\n'
    ).encode()
    tail = f"\r\n--{boundary}--\r\n".encode()

    class Dribble:
        """A stream that only ever hands over a few bytes at a time."""

        def __init__(self, data):
            self.data = data
            self.pos = 0

        def read(self, size=-1):
            want = 8 if size is None or size < 0 else min(size, 8)
            piece = self.data[self.pos : self.pos + want]
            self.pos += len(piece)
            return piece

        def readable(self):
            return True

        def close(self):
            pass

    small = head + b"dummy" + tail
    result = MultiPartParser(max_form_memory_size=limit).parse(
        BytesIO(small), boundary.encode(), len(small)
    )
    fields = result[0] if isinstance(result, tuple) else result
    control = fields["dummy"] == "dummy"

    big = head + b"\r\n".join([b"a" * 8] * 300) + tail
    try:
        MultiPartParser(max_form_memory_size=limit).parse(
            Dribble(big), boundary.encode(), len(big)
        )
    except RequestEntityTooLarge:
        return {
            "control": control,
            "state": "closed",
            "saw": "A form field that grew past the limit in small pieces was stopped.",
        }
    return {
        "control": control,
        "state": "open",
        "saw": "A form field that grew past the limit in small pieces was accepted.",
    }
