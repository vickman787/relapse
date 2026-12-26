# Credits

Gate 1 uses:

- Python 3.12, Python Software Foundation Licence.
- Docker base image `python:3.12-slim`.
- Test packages, downloaded as wheels and run only in the sealed container:
  Jinja2, MarkupSafe, Flask, Werkzeug, itsdangerous, Click, Blinker, urllib3.
  Each keeps its own licence inside its wheel.
- Hole records come from OSV, https://osv.dev, from Gate 2 on.

AI model used by Relapse: not chosen yet.
