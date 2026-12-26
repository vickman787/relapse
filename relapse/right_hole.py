"""Right-hole test: remove only this hole's fix from the fixed
version. The check must say open again. If it still says closed,
it tested a different hole fixed in the same release."""
import json, re, shutil, urllib.request
from pathlib import Path

WRONG = "Closed even with this hole's fix removed. You tested a different hole."

def fix_commit_files(fix_links):
    """Files changed by the fix commit linked in OSV, or None."""
    for link in fix_links or []:
        match = re.match(r"https://github\.com/([^/]+/[^/]+)/commit/([0-9a-f]{40})", link)
        if not match:
            continue
        repo, sha = match.groups()
        request = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/commits/{sha}",
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "relapse"})
        try:
            with urllib.request.urlopen(request, timeout=30) as reply:
                data = json.load(reply)
        except Exception:
            return None
        return [f["filename"] for f in data.get("files", [])]
    return None

def revert_fix_files(fixed_pkg, bad_pkg, changed_files):
    """Copy fixed pkg, put back changed files from bad pkg.
    Returns (copy_dir, reverted) or (None, [])."""
    fixed_pkg, bad_pkg = Path(fixed_pkg), Path(bad_pkg)
    copy = fixed_pkg.parent / (fixed_pkg.name + "-fix-removed")
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(fixed_pkg, copy)
    reverted = []
    for name in changed_files:
        # repo path like src/werkzeug/security.py -> werkzeug/security.py
        parts = Path(name).parts
        for start in range(len(parts)):
            rel = Path(*parts[start:])
            source, target = bad_pkg / rel, copy / rel
            if source.is_file() and target.is_file():
                shutil.copyfile(source, target)
                reverted.append(str(rel))
                break
    if not reverted:
        return None, []
    return copy, reverted

def right_hole_verdict(reading, same_version_others):
    """reading: Reading or None. Returns (ok, note)."""
    if reading is None:
        if same_version_others:
            return False, "right hole not confirmed"
        return True, "only known hole fixed in this version"
    if reading.state == "open" and reading.control:
        return True, "open again with fix removed"
    if reading.state == "closed":
        return False, WRONG
    if same_version_others:
        return False, "right hole not confirmed"
    return True, "only known hole fixed in this version"
