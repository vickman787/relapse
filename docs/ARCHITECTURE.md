# Architecture

One page. AI proposes, plain code decides.

- `relapse/collect.py` reads fixed holes from OSV and releases from PyPI.
  Aliases are merged, withdrawn records skipped, branches kept separate.
  Severity is shown only when OSV provides it.
- `relapse/write.py` asks the AI writer for a small check, with the wheel
  diff between bad and fixed versions. At most 3 tries, each retry carries
  the judge's exact rejection.
- `relapse/judge.py` scans the check (no subprocess, network, file access
  outside /tmp, version reading) and judges it: open on bad, closed on
  fixed, normal-use control passes, same answer 3 times each, every
  installable range pair.
- `relapse/run.py` runs checks only in the sealed Docker container:
  `--network none`, read-only, caps dropped, user 65534, 30 second limit.
  No Docker means stop. Never run on the host.
- `relapse/action_check.py` is the GitHub action: holes and checks load
  from the base commit, never the pull request. Base and change both run
  in the container. Closed to open fails with "This change opens an old
  hole again." Cannot test fails: "Not tested. We cannot say it is safe."
- `web/` is a static site showing saved results from `results/`, written
  into the HTML at build time by `scripts/site_data.py`.
- Every number comes from `results/`. `relapse numbers` rebuilds
  `results/numbers.json` from the study, removal and unused files.


## The right-hole test

A check can pass for the wrong reason. One loop check said it tested
a Windows path hole, but really tested a form memory limit fixed in
the same release. So the judge now removes only this hole's fix from
the fixed version and runs the check again. It must say open. If it
still says closed, it tested a different hole, and plain code
rejects it. The agent loop result is 0 of 3 accepted in the first batch and 3 of 6 in the second.
