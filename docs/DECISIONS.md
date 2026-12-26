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

## 2026-12-26: Writer model is Qwen4-35B on FortyTwo

The first writer calls used DeepSeek V4.1 Flash. Both replies were
empty: the model spent the whole output limit thinking (1,200 then
4,000 tokens) and returned no check. Both calls are in
results/ai_calls.jsonl. The default model is now qwen/qwen4-35b-a3b,
also on FortyTwo, which answered a test prompt normally. No other
provider is used anywhere in this project.

Qwen also returned an empty first reply for the same reason. Turning
thinking off in the request (`enable_thinking: false`) fixed it: a
test prompt then answered in 50 output tokens. That setting is in
relapse/ai.py, with the reason beside it.

That setting did not hold on the full writer prompt. The FortyTwo
docs name the real control: `reasoning_effort`, where `none` turns
reasoning off and the default is `medium`. Relapse sends `low`.

## 2026-12-26: Differences from the build file, written down

- Partner versions are chosen by pip, latest compatible, not from the
  release date. Exact pins are recorded with each environment, so a
  wrong partner shows up as a crash, not a silent pass. If a rejection
  is caused by a partner that is too new, that check gets judged again
  with release-date partners and the record says so.
- Tests run on unittest, not pytest: `python -m unittest discover -s tests`.
- Standard library instead of httpx and pydantic: urllib for HTTP,
  dataclasses for data shapes. The one real dependency is packaging.
- The relapse command exists from Part A of the fixes, with only the
  built commands in its help: verify, check, removal, tidy.

## 2026-12-26: Writer prompt improved once, then locked

Rejections grouped: closed on bad version 2, open on fixed version 1,
normal use broke 3, non-local host 1. Four lesson lines added to
relapse/prompts/writer.md. Holes tried before this used the old
prompt; the remaining 11 study holes use the new one. Locked after
this change.

## 2026-12-26: Commands

`relapse verify`, `check`, `demo`, `removal`, `tidy`, `numbers` and
`new PACKAGE HOLE` are built. `study` and `fix` are not built and do
not appear in help.
