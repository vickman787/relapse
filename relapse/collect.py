"""Collector: read old holes from OSV and releases from PyPI.

Plain code only. No AI, and no package code ever runs here.
Text from OSV and PyPI is data. It is never followed as instructions.
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from packaging.version import InvalidVersion, Version

from .models import Hole, Pair, Range

OSV_QUERY = "https://api.osv.dev/v1/query"
PYPI_JSON = "https://pypi.org/pypi/{name}/json"


def _post_json(url, payload, fetch=None):
    if fetch is not None:
        return fetch(url, payload)
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "relapse/0.1"},
    )
    with urllib.request.urlopen(request, timeout=15) as reply:
        return json.loads(reply.read().decode())


def _get_json(url, fetch=None):
    if fetch is not None:
        return fetch(url, None)
    request = urllib.request.Request(url, headers={"User-Agent": "relapse/0.1"})
    with urllib.request.urlopen(request, timeout=15) as reply:
        return json.loads(reply.read().decode())


def _with_retries(call, tries=3, sleep=time.sleep):
    """Retry 3 times with growing waits, then raise what went wrong."""
    last = None
    for attempt in range(tries):
        try:
            return call()
        except Exception as error:  # network, bad reply, anything
            last = error
            if attempt < tries - 1:
                sleep(2**attempt)
    raise last


def fetch_osv_records(package, fetch=None, sleep=time.sleep):
    """Every OSV record for one PyPI package, page by page."""
    records = []
    token = None
    while True:
        payload = {"package": {"name": package, "ecosystem": "PyPI"}}
        if token:
            payload["page_token"] = token
        page = _with_retries(
            lambda: _post_json(OSV_QUERY, payload, fetch), sleep=sleep
        )
        records.extend(page.get("vulns") or [])
        token = page.get("next_page_token")
        if not token:
            return records


def _ranges_of(record, package):
    ranges = []
    versions = []
    for affected in record.get("affected") or []:
        pkg = affected.get("package") or {}
        if pkg.get("ecosystem") not in (None, "PyPI"):
            continue
        if pkg.get("name") and pkg["name"].lower() != package.lower():
            continue
        versions.extend(affected.get("versions") or [])
        for raw in affected.get("ranges") or []:
            if raw.get("type") not in ("ECOSYSTEM", "SEMVER", None):
                continue
            current = None
            for event in raw.get("events") or []:
                if "introduced" in event:
                    current = Range(introduced=str(event["introduced"]))
                    ranges.append(current)
                elif "fixed" in event:
                    if current is None:
                        current = Range()
                        ranges.append(current)
                    current.fixed = str(event["fixed"])
                    current = None
                elif "last_affected" in event:
                    if current is None:
                        current = Range()
                        ranges.append(current)
                    current.last_affected = str(event["last_affected"])
                    current = None
    return ranges, versions


def _severity_of(record):
    """Severity only if OSV gives it. Never make up a score."""
    for item in record.get("severity") or []:
        score = item.get("score")
        if score:
            return str(score)
    specific = record.get("database_specific") or {}
    if specific.get("severity"):
        return str(specific["severity"])
    return None


def _hole_of(record, package):
    ranges, versions = _ranges_of(record, package)
    references = []
    fix_links = []
    for ref in record.get("references") or []:
        url = ref.get("url")
        if not url:
            continue
        references.append(url)
        # Fix links may be labelled WEB, not FIX. A commit link in the
        # project repo is the useful one.
        if "/commit/" in url or ref.get("type") == "FIX":
            fix_links.append(url)
    return Hole(
        id=record["id"],
        aliases=list(record.get("aliases") or []),
        summary=record.get("summary") or "",
        details=record.get("details") or "",
        ranges=ranges,
        versions=versions,
        severity=_severity_of(record),
        fix_links=fix_links,
        references=references,
        published=record.get("published"),
        modified=record.get("modified"),
    )


def join_records(records, package):
    """Join records that share an id or alias, so one hole is one brick.

    Withdrawn records are skipped.
    """
    live = [r for r in records if not r.get("withdrawn") and r.get("id")]
    parent = {}

    def find(name):
        parent.setdefault(name, name)
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    for record in live:
        names = [record["id"], *(record.get("aliases") or [])]
        for name in names[1:]:
            parent[find(name)] = find(names[0])

    groups = {}
    for record in live:
        groups.setdefault(find(record["id"]), []).append(record)

    holes = []
    for group in groups.values():
        parts = [_hole_of(record, package) for record in group]
        ids = sorted({p.id for p in parts} | {a for p in parts for a in p.aliases})
        # Prefer a GHSA id as the main name when there is one.
        main = next((i for i in ids if i.startswith("GHSA-")), ids[0])
        hole = Hole(id=main, aliases=[i for i in ids if i != main])
        seen_ranges = set()
        for part in parts:
            hole.summary = hole.summary or part.summary
            hole.details = hole.details or part.details
            hole.severity = hole.severity or part.severity
            hole.published = hole.published or part.published
            hole.modified = hole.modified or part.modified
            for rng in part.ranges:
                key = (rng.introduced, rng.fixed, rng.last_affected)
                if key not in seen_ranges:
                    seen_ranges.add(key)
                    hole.ranges.append(rng)
            for version in part.versions:
                if version not in hole.versions:
                    hole.versions.append(version)
            for link in part.fix_links:
                if link not in hole.fix_links:
                    hole.fix_links.append(link)
            for link in part.references:
                if link not in hole.references:
                    hole.references.append(link)
        holes.append(hole)
    holes.sort(key=lambda h: h.id)
    return holes


def collect_holes(package, fetch=None, raw_dir=None, sleep=time.sleep):
    """Fetch and join every hole for one package.

    The raw OSV reply is saved with the time it was fetched, when a
    raw folder is given.
    """
    records = fetch_osv_records(package, fetch=fetch, sleep=sleep)
    if raw_dir is not None:
        raw_dir = Path(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        (raw_dir / f"osv-{package}-{stamp}.json").write_text(
            json.dumps(
                {
                    "package": package,
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "records": records,
                },
                indent=2,
            )
            + "\n"
        )
    return join_records(records, package)


def fetch_releases(package, fetch=None, sleep=time.sleep):
    """PyPI releases: version, yanked or not, wheel or not, upload time."""
    data = _with_retries(
        lambda: _get_json(PYPI_JSON.format(name=package), fetch), sleep=sleep
    )
    releases = {}
    for version, files in (data.get("releases") or {}).items():
        if not files:
            releases[version] = {"yanked": False, "wheel": False, "uploaded": None}
            continue
        releases[version] = {
            "yanked": all(f.get("yanked") for f in files),
            "wheel": any(
                f.get("packagetype") == "bdist_wheel" and not f.get("yanked")
                for f in files
            ),
            "uploaded": min(
                (f.get("upload_time_iso_8601") or "" for f in files), default=None
            )
            or None,
        }
    return releases


def _version(text):
    try:
        return Version(text)
    except InvalidVersion:
        return None


def is_affected(hole, version_text):
    """Does OSV say this version should be open?

    This is the table in section 6 of the build file. It is what stops
    a version on another branch being called a comeback.
    """
    version = _version(version_text)
    if version is None:
        return False
    if version_text in hole.versions:
        return True
    for rng in hole.ranges:
        introduced = _version(rng.introduced) if rng.introduced != "0" else None
        if introduced is not None and version < introduced:
            continue
        if rng.fixed is not None:
            fixed = _version(rng.fixed)
            if fixed is not None and version >= fixed:
                continue
            return True
        if rng.last_affected is not None:
            last = _version(rng.last_affected)
            if last is not None and version > last:
                continue
            return True
        return True
    return False


def pick_pairs(hole, releases):
    """One test pair per range with a fix.

    Fixed version is the exact ``fixed`` version. Bad version is the
    newest normal release inside that same range, just before the fix.
    Pre-releases and yanked releases are skipped. Versions are compared
    with packaging.version, never as plain text.
    """
    pairs = []
    for rng in hole.ranges:
        if rng.fixed is None:
            continue
        fixed = _version(rng.fixed)
        if fixed is None:
            continue
        introduced = _version(rng.introduced) if rng.introduced != "0" else None
        bad = None
        for text, info in releases.items():
            version = _version(text)
            if version is None or version.is_prerelease or info.get("yanked"):
                continue
            if version >= fixed:
                continue
            if introduced is not None and version < introduced:
                continue
            if bad is None or version > _version(bad):
                bad = text
        if bad is None:
            continue
        if any(p.bad == bad and p.fixed == rng.fixed for p in pairs):
            continue
        pairs.append(
            Pair(
                bad=bad,
                fixed=rng.fixed,
                bad_installable=bool(releases.get(bad, {}).get("wheel")),
                fixed_installable=bool(releases.get(rng.fixed, {}).get("wheel")),
            )
        )
    return pairs
