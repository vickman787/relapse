# Credits

Gate 1 uses:

- Python 3.12, Python Software Foundation Licence.
- Docker base image `python:3.12-slim`.
- Test packages, downloaded as wheels and run only in the sealed container:
  Jinja2, MarkupSafe, Flask, Werkzeug, itsdangerous, Click, Blinker, urllib3.
  Each keeps its own licence inside its wheel.
- Hole records come from OSV, https://osv.dev, from Gate 2 on.

AI model used by Relapse: not chosen yet.

Gate 2 adds:

- `packaging` (Apache-2.0 or BSD-2-Clause), for comparing versions.
- Hole records from OSV and release lists from PyPI, read over their
  public APIs. HTTP uses the Python standard library.

Gate 3 adds:

- AI model `qwen/qwen4-35b-a3b` through FortyTwo
  (https://api.fortytwo.network/v1), for writing checks and plain
  explanations. DeepSeek V4.1 Flash was tried first and returned
  empty replies; see docs/DECISIONS.md.

Gate 5 adds fonts, hosted in web/static/fonts with their licences:
Montserrat, Inter and JetBrains Mono, all under the SIL Open Font
License 1.1.
