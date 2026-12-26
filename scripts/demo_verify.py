"""Gate 4 proof on relapse-demo, in the sealed container.

For each demo version: run the saved check. Then trace the change
that removed the fix line, put the line back in a copy of 2.3, and
run the check again. Writes results/demo.json from real output.

Usage: python scripts/demo_verify.py [path-to-relapse-demo]
Without a path it clones the public demo repo.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from relapse.run import NoDocker, build_image, run_in_container
from relapse.trace import find_removal, restore_line

CHECK = ROOT / "checks" / "demo" / "fileserver_path.py"
VERSIONS = ["1.4", "1.5", "2.2", "2.3"]
NEEDLE = "check_inside(PUBLIC, path)"


def version_source(repo, version):
    """fileserver.py at a version, by tag or by commit subject."""
    for ref in (f"v{version}", version):
        done = subprocess.run(
            ["git", "-C", str(repo), "show", f"{ref}:fileserver.py"],
            capture_output=True, text=True,
        )
        if done.returncode == 0:
            return done.stdout
    log = subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%H %s"],
        capture_output=True, text=True,
    ).stdout
    for line in log.splitlines():
        commit, _, subject = line.partition(" ")
        if subject.startswith(f"Version {version}:"):
            return subprocess.run(
                ["git", "-C", str(repo), "show", f"{commit}:fileserver.py"],
                capture_output=True, text=True, check=True,
            ).stdout
    raise SystemExit(f"Version {version} not found in {repo}")


def run_version(source, tmp, label):
    folder = Path(tmp) / label
    folder.mkdir(parents=True)
    (folder / "fileserver.py").write_text(source)
    reading, timed_out = run_in_container(CHECK, folder)
    return {"state": reading.state, "saw": reading.saw, "timed_out": timed_out}


def main():
    try:
        build_image()
    except NoDocker as error:
        print(error)
        return 2
    with tempfile.TemporaryDirectory(prefix="relapse-demo-") as tmp:
        if len(sys.argv) > 1:
            repo = Path(sys.argv[1])
        else:
            repo = Path(tmp) / "relapse-demo"
            subprocess.run(
                ["git", "clone", "--quiet",
                 "https://github.com/vickman787/relapse-demo", str(repo)],
                check=True,
            )
        readings = {}
        for version in VERSIONS:
            readings[version] = run_version(
                version_source(repo, version), tmp, f"v{version}"
            )
            print(version, readings[version]["state"], readings[version]["saw"])
        removal = find_removal(repo, NEEDLE)
        print("removal:", removal)
        fixed_source = restore_line(
            version_source(repo, "2.3"), NEEDLE, "path = os.path.join(PUBLIC, name)"
        )
        fixed = None
        if fixed_source:
            fixed = run_version(fixed_source, tmp, "v2.3-fixed")
            print("2.3 with line restored:", fixed["state"], fixed["saw"])
    result = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "readings": readings,
        "removal": removal,
        "restored": fixed,
        "comeback": readings["2.3"]["state"] == "open"
        and readings["2.2"]["state"] == "closed",
    }
    out = ROOT / "results" / "demo.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {out}")
    ok = (
        readings["1.4"]["state"] == "open"
        and readings["1.5"]["state"] == "closed"
        and readings["2.2"]["state"] == "closed"
        and readings["2.3"]["state"] == "open"
        and removal is not None
        and fixed is not None
        and fixed["state"] == "closed"
    )
    print("Gate 4:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
