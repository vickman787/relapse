"""Removal test, section 11: delete the fix from a copy of the newest
real package, confirm it still starts, run the check. It should say open.

Label: "We removed the fix on purpose in our own copy. The public
package is not affected."

Hand-written checks and AI-written checks are counted separately.
Needs Docker. Without it, it stops. Writes results/removal.json.
"""

import difflib
import json
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from relapse.collect import collect_holes, fetch_releases
from relapse.envs import CannotInstall, build_env
from relapse.run import NoDocker, build_image, run_in_container
from relapse.write import _wheel_files

HAND = [
    ("jinja2", "GHSA-h5c8-rqwp-cp95", "3.1.2", "3.1.3", "checks/hand/jinja2_ghsa_h5c8.py"),
    ("jinja2", "GHSA-h75v-3vvj-5mfj", "3.1.3", "3.1.4", "checks/hand/jinja2_ghsa_h75v.py"),
    ("flask", "GHSA-m2qf-hxjv-5gpq", "2.3.1", "2.3.2", "checks/hand/flask_ghsa_m2qf.py"),
    ("urllib3", "GHSA-v845-jxx5-vc9f", "1.26.16", "1.26.17", "checks/hand/urllib3_ghsa_v845.py"),
]


def fix_lines(package, bad, fixed):
    """Lines the fix added, per file. Those are what we delete."""
    with tempfile.TemporaryDirectory(prefix="relapse-removal-diff-") as tmp:
        before = _wheel_files(package, bad, tmp)
        after = _wheel_files(package, fixed, tmp)
    added = {}
    for name in sorted(set(before) & set(after)):
        lines = []
        for line in difflib.unified_diff(
            before[name].splitlines(), after[name].splitlines(), lineterm=""
        ):
            if line.startswith("+") and not line.startswith("+++"):
                text = line[1:].strip()
                if text and not text.startswith("#"):
                    lines.append(text)
        if lines:
            added[name] = lines
    return added


def fix_commit_lines(package, hole):
    """Lines added by the real fix commits, per package file."""
    import urllib.request
    rec = next((h for h in collect_holes(package)
                if h.id == hole or hole in h.aliases), None)
    added = {}
    if not rec:
        return added
    for link in rec.fix_links:
        if "/commit/" not in link:
            continue
        try:
            with urllib.request.urlopen(link + ".patch", timeout=30) as reply:
                patch = reply.read().decode("utf-8", "replace")
        except Exception:
            continue
        current = None
        for line in patch.splitlines():
            if line.startswith("+++ b/"):
                current = line[6:]
                for prefix in ("src/", "lib/"):
                    if current.startswith(prefix):
                        current = current[len(prefix):]
            elif current and line.startswith("+") and not line.startswith("+++"):
                text = line[1:].strip()
                if text and not text.startswith("#"):
                    added.setdefault(current, []).append(text)
    return added


def newest_version(package):
    releases = fetch_releases(package)
    from packaging.version import Version
    normal = [version for version, info in releases.items()
              if not info["yanked"] and info["wheel"]
              and not Version(version).is_prerelease]
    normal.sort(key=Version)
    return normal[-1] if normal else None


def run_one(kind, package, hole, bad, fixed, check_file, tmp, target=None):
    tmp = Path(tmp) / f"{kind}-{hole}"
    tmp.mkdir(parents=True, exist_ok=True)
    entry = {
        "kind": kind, "package": package, "hole": hole,
        "bad": bad, "fixed": fixed, "check_file": check_file,
        "label": "We removed the fix on purpose in our own copy. "
                 "The public package is not affected.",
    }
    newest = target or newest_version(package)
    entry["newest"] = newest
    if not newest:
        entry["result"] = "cannot_test"
        entry["reason"] = "no installable newest version"
        return entry
    try:
        pkg, pins = build_env(package, newest, tmp)
    except CannotInstall as error:
        entry["result"] = "cannot_test"
        entry["reason"] = str(error)
        return entry
    entry["pins"] = pins
    # Delete the fix lines in a copy of the newest package. Lines the
    # fix added are deleted; a line the fix changed is put back to
    # the bad wording. Each file must still parse, or that file is
    # left alone. Reverting whole files broke old flask and urllib3
    # inside new versions, so that is only the fallback.
    import ast
    HAND = {
        # Right branch (2.x) fix 644124e: protection is the word Cookie.
        "GHSA-v845-jxx5-vc9f": ("urllib3/util/retry.py",
            '["Cookie", "Authorization", "Proxy-Authorization"]',
            '["Authorization", "Proxy-Authorization"]'),
    }
    if hole in HAND:
        name, old, new = HAND[hole]
        target = pkg / name
        if not target.exists() or target.read_text().count(old) != 1:
            raise SystemExit(f"HAND text for {hole} not found exactly once")
        if True:
            target.write_text(target.read_text().replace(old, new))
            entry["method"] = "lines chosen by hand"
            entry["files_reverted_to_bad"] = [name]
            entry["fix_lines_removed"] = 1
            reading, _ = run_in_container(ROOT / check_file, pkg)
            entry["state"] = reading.state
            entry["saw"] = reading.saw
            entry["control_ok"] = reading.control
            entry["result"] = ("caught" if reading.state == "open"
                               else "cannot_test" if reading.state == "cannot_test"
                               else "missed")
            return entry
    added = fix_commit_lines(package, hole) or fix_lines(package, bad, fixed)
    with tempfile.TemporaryDirectory(prefix="relapse-removal-files-") as diff_tmp:
        before = _wheel_files(package, bad, diff_tmp)
        after = _wheel_files(package, fixed, diff_tmp)
    removed = 0
    reverted = []
    for name, lines in added.items():
        target = pkg / name
        if not target.exists():
            continue
        text = target.read_text()
        new_text = text
        count = 0
        for line in lines:
            kept = []
            for current in new_text.splitlines(True):
                if current.strip() == line:
                    count += 1
                    continue
                kept.append(current)
            new_text = "".join(kept)
        if count:
            try:
                ast.parse(new_text)
            except SyntaxError:
                continue
            target.write_text(new_text)
            reverted.append(name)
            removed += count
    method = "fix lines deleted"
    if removed == 0:
        method = "whole old file"
        for name in sorted(set(before) & set(after)):
            if before[name] == after[name]:
                continue
            target = pkg / name
            if not target.exists():
                continue
            target.write_text(before[name])
            reverted.append(name)
            removed += 1
    entry["files_reverted_to_bad"] = reverted
    entry["fix_lines_removed"] = removed
    entry["method"] = method
    if removed == 0:
        entry["result"] = "cannot_test"
        entry["reason"] = "changed files not found in newest version, nothing deleted"
        return entry
    reading, _timed_out = run_in_container(ROOT / check_file, pkg)
    entry["state"] = reading.state
    entry["saw"] = reading.saw
    entry["control_ok"] = reading.control
    entry["result"] = "caught" if reading.state == "open" else "missed"
    if reading.state == "cannot_test":
        entry["result"] = "cannot_test"
    return entry


def main():
    try:
        build_image()
    except NoDocker as error:
        print(error)
        return 2
    entries = []
    study = json.loads((ROOT / "study" / "holes.json").read_text())
    pairs = {h["hole"]: (h["package"], h["pairs"][0]) for h in study["holes"]}
    with tempfile.TemporaryDirectory(prefix="relapse-removal-") as tmp:
        for package, hole, bad, fixed, check in HAND:
            entries.append(run_one("hand", package, hole, bad, fixed, check, tmp))
            print("hand", package, hole, entries[-1]["result"])
        # Reviewer versions: the same hand checks, fix deleted from a
        # copy of these fixed versions too, counted separately.
        for package, hole, bad, fixed, check, target in [
            ("jinja2", "GHSA-h5c8-rqwp-cp95", "3.1.2", "3.1.3", HAND[0][4], "3.1.6"),
            ("jinja2", "GHSA-h75v-3vvj-5mfj", "3.1.3", "3.1.4", HAND[1][4], "3.1.6"),
            ("flask", "GHSA-m2qf-hxjv-5gpq", "2.3.1", "2.3.2", HAND[2][4], "3.1.0"),
            ("urllib3", "GHSA-v845-jxx5-vc9f", "1.26.16", "1.26.17", HAND[3][4], "2.5.0"),
        ]:
            e = run_one("hand_reviewer", package, hole, bad, fixed, check, tmp, target)
            entries.append(e)
            print("hand_reviewer", package, hole, target, e["result"])
        for judge_file in sorted((ROOT / "results").glob("judge-*.json")):
            judged = json.loads(judge_file.read_text())
            if not judged.get("accepted"):
                continue
            hole = judged["hole"]
            package, pair = pairs[hole]
            slug = hole.lower().replace("-", "_")
            check = f"checks/ai/{package}_{slug}.py"
            entries.append(
                run_one("ai", package, hole, pair["bad"], pair["fixed"], check, tmp)
            )
            print("ai", package, hole, entries[-1]["result"])
    out = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "label": "We removed the fix on purpose in our own copy. "
                 "The public package is not affected.",
        "hand_written": [e for e in entries if e["kind"] == "hand"],
        "ai_written": [e for e in entries if e["kind"] == "ai"],
        "hand_reviewer_versions": [e for e in entries if e["kind"] == "hand_reviewer"],
    }
    (ROOT / "results" / "removal.json").write_text(json.dumps(out, indent=1))
    print("Wrote results/removal.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
