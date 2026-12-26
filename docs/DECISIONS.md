# Decisions

## 2026-12-26: Gate 1 runs on GitHub Actions

The build machine for this session has no Docker and no other container
runtime. The build file says checks must never run outside the sealed
container, so Gate 1 does not run on that machine.

Gate 1 runs on GitHub Actions instead. The runner has Docker. The same
`scripts/gate1_verify.py` runs there and writes `results/verify.json`.

The live site plan is still open. A site host without Docker can show saved
results, with live tests off, as the build file allows. A worker with Docker
is only needed for live queued tests.

## 2026-12-26: Gate 2 uses the standard library where it is enough

The build file suggests httpx, pydantic, typer and pytest. Gate 2 needs
none of them yet: HTTP is urllib, data shapes are dataclasses, and tests
run on unittest, which pytest can also run. The one real dependency is
packaging, for version comparison. Fewer parts, same rules. Tools get
added when a gate needs them, and listed in CREDITS.md when they are.
