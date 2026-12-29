<p align="center">
  <img src="web/static/logo.svg" alt="Relapse" width="320">
</p>

<p align="center"><b>Old security holes come back. Relapse proves it before you ship.</b></p>

<p align="center">
  <a href="https://relapse.verdiktlabs.site">Live site</a> ·
  <a href="https://youtu.be/8mJNVKA43Xg">Demo video</a> ·
  <a href="docs/ARCHITECTURE.md">How it is built</a> ·
  <a href="docs/SAFETY.md">Safety</a>
</p>

**See it block a real change:**
[Pull request #3](https://github.com/vickman787/relapse-demo/pull/3) removes the
protection and merging is blocked.
[Pull request #4](https://github.com/vickman787/relapse-demo/pull/4) is harmless
and passes. Both are left open for judges.

![urllib3 wall on the live site](docs/urllib3-wall.jpg)

![Pull request #3 blocked by Relapse](docs/pr3-blocked.jpg)


Contents: [Problem](#the-problem) · [What it does](#what-it-does) · [Try it](#try-it) · [Results](#results) · [How it works](#how-it-works) · [Right-hole test](#the-right-hole-test) · [Use it on GitHub](#use-it-on-github) · [Safety](#safety) · [Tests](#tests) · [Project layout](#project-layout) · [Credits](#credits)

## The problem

A security fix is often one or two lines. Months later, someone tidies the code
and removes them. The app still works. The tests still pass. The hole is open again.

Most tools compare version numbers. A new version looks safe, even if the fix is gone.

Relapse runs the code and checks.

## Who this is built for

Python maintainers and teams shipping with AI coding agents. Their issue:
a tidy-up, refactor or agent edit can quietly remove a one-line security
fix, normal tests still pass, and nobody notices until the old hole is
exploited again. Relapse proves whether each already-fixed hole is still
closed, and blocks the change on GitHub if one has reopened.

## What it does

1. **Finds** the security holes a Python project has already fixed, from OSV.
2. **Writes** a small, safe check for each one, using AI.
3. **Tests the check itself.** It must say "open" on the old bad version and
   "closed" on the fixed one, three times each, in a sealed container.
   If not, it is thrown away.
4. **Runs** the check on newer code and on pull requests.
5. **Explains** what a hacker could do, in plain words.
6. **Suggests** the missing lines, and can block the change on GitHub.

> AI writes the check. Plain code decides the answer.

## Try it

**In your browser:** open https://relapse.verdiktlabs.site. No sign-in.

**On your computer:** you need Python 3.12 and Docker.

```bash
git clone https://github.com/vickman787/relapse
cd relapse
python -m venv .venv
source .venv/bin/activate
pip install -e .
relapse verify
relapse demo
relapse numbers
```

`relapse verify` needs no AI key. To write a new check with AI, set
`AI_API_KEY` and run `relapse new PACKAGE HOLE_ID`.

## Results

We chose 20 old holes before we started, and we report all of them.
Every number is in [results/numbers.json](results/numbers.json), rebuilt by
`relapse numbers`.

| Question | Result | Source |
|---|---|---|
| AI-written checks accepted by the judge | 8 of 20 | [study.json](results/study.json) |
| With the first prompt | 2 of 9 | [study.json](results/study.json) |
| With the improved prompt | 6 of 11 | [study.json](results/study.json) |
| Unused versions matching the public record | 13 of 13 (8 open, 5 closed) | [unused.json](results/unused.json) |
| Removed fixes caught, AI checks | 6 caught, 2 could not be tested, 0 missed, of 8 | [removal.json](results/removal.json) |
| Removed fixes caught, hand checks | 4 caught, 0 could not be tested, 0 missed, of 4 | [removal.json](results/removal.json) |
| Coding agent removed the check while tidying | 0 of 5 | [tidy_test](results/tidy_test) |
| Checks that test the right hole | 8 of 8: 7 automatic, 1 lines chosen by hand | [right_hole.json](results/right_hole.json) |
| Agent loop, first batch | 0 of 3 | [extra](results/extra) |
| Agent loop, second batch | 3 of 6 | [extra](results/extra) |

**What went wrong:** 10 checks were rejected, mostly because normal use broke
or the check said closed on the bad version. 2 old pyyaml versions have no
wheel for Python 3.12 and could not be installed. Rejections are reported,
not hidden.

The tidy test was one model (Qwen) on one 43-line file, given one prompt.
It does not prove that agents never remove checks. In the demo, we removed
the line by hand and label it that way everywhere.

AI call records are in `results/ai_calls.jsonl`. Batch 2 calls ran in CI and were not saved there, so they are not included. The `cost_usd` field in old
records is an estimate from guessed prices, not a bill. No dollar total is
published.

## How it works

```mermaid
flowchart LR
  A[Old holes from OSV] --> B[AI writes a check]
  B --> C{Judge: open on bad,<br/>closed on fixed?}
  C -- no, 3 tries --> B
  C -- yes --> R{Right-hole test:<br/>fix removed, open again?}
  R -- no --> B
  R -- yes --> D[Sealed container]
  D --> E[Newer versions<br/>and your changes]
  E --> F[Plain words, fix, block]
```

- **The judge is plain code.** The AI cannot mark its own work.
- **Each check has a control.** Normal use must work, so a crash never counts as "closed".
- **Branches are read separately.** A fix in 1.26.17 says nothing about 2.0.5.

Read more in [ARCHITECTURE.md](docs/ARCHITECTURE.md).

## The right-hole test

A check can pass for the wrong reason. One loop check said it tested a
Windows path hole, but really tested a form memory limit fixed in the
same release. So the judge removes only this hole's fix from the fixed
version and runs the check again. It must say open.

| Case | Result |
|---|---|
| Study checks | 8 of 8 test the right hole: 7 confirmed automatically, 1 with lines chosen by hand |
| Loop check f9vj | Rejected: closed even with this hole's fix removed |
| Agent loop, first batch | 0 of 3 accepted |
| Agent loop, second batch | 3 of 6 accepted |

Loop example, batch 2: tornado GHSA-5cjw try 1 broke normal use
(ImportError: RemoveSlashHandler), that exact reason went back to the
writer, try 2 passed judge and right-hole test. Accepted checks test:
pillow BMP delta memory, tornado triple-slash redirect, tornado folded
header refusal.

In 6 of the 12 removal tests we put back a whole old file, not only the fix lines.

## Use it on GitHub

Save holes and checks in `.relapse/` on your main branch. Add this workflow:

```yaml
name: Relapse
on: pull_request
permissions:
  contents: read
jobs:
  relapse:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
        with: {ref: "${{ github.event.pull_request.base.sha }}", path: base, persist-credentials: false}
      - uses: actions/checkout@v4
        with: {path: change, persist-credentials: false}
      - uses: vickman787/relapse/action@ab8424ad2fc2223fa46fead866e87d60362678bd
        with: {base: base, change: change}
```

Then Settings, Rules, Rulesets, New branch ruleset, Active, default
branch, Require status checks to pass, add `relapse`. GitHub blocks the merge only if you make it
required. See [relapse-demo](https://github.com/vickman787/relapse-demo).

Today the action only works when the code sits in the repo root and needs
no other packages.

## Safety

Checks run only in a sealed container: no network, read-only code, dropped
capabilities, time limit. Pull request code is never run on the runner.
Relapse is for accidents, not attackers: the check and the pull request
code run in the same Python process inside the container, so a hostile
change could print a fake "closed". See [SAFETY.md](docs/SAFETY.md).

## Limits

- Python and PyPI only.
- It finds old holes coming back. It does not find new holes.
- Live tests on the website are off. The site shows saved results.
- The action needs code in the repo root, with no extra packages.

## Tests

```bash
python -m unittest discover -s tests
```

## Project layout

- `relapse/` collector, writer, judge, right-hole test, agent loop
- `checks/` hand and AI-written checks
- `results/` every number, from real runs
- `study/` the 20 holes chosen before the study
- `web/` the live site, saved results only
- `action/` the GitHub action


## Credits

See [CREDITS.md](CREDITS.md). Apache-2.0.



