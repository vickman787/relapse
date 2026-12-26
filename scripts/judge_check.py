"""Judge one AI-written check in the sealed container.

Usage: python scripts/judge_check.py PACKAGE HOLE_ID CHECK_FILE
Pairs come from study/holes.json. Writes results/judge-HOLE_ID.json
from real container output only, and prints one line per reading.
Needs Docker. Without it, it stops.
"""
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from relapse.envs import CannotInstall, build_env
from relapse.accept import accept_check
from relapse.collect import collect_holes
from relapse.right_hole_run import make_right_hole_run
from relapse.models import Pair, Reading
from relapse.run import NoDocker, build_image, run_in_container


def main(argv):
    package, hole_id, check_file = argv[1], argv[2], Path(argv[3])
    study = json.loads((ROOT / "study" / "holes.json").read_text())
    entry = next(h for h in study["holes"] if h["hole"] == hole_id)
    pairs = [Pair(p["bad"], p["fixed"]) for p in entry["pairs"]]
    source = check_file.read_text()

    try:
        build_image()
    except NoDocker as error:
        print(error)
        return 2

    envs = {}
    pins = {}
    with tempfile.TemporaryDirectory(prefix="relapse-judge-") as tmp:
        for pair in pairs:
            for version in (pair.bad, pair.fixed):
                if version in envs:
                    continue
                try:
                    envs[version], pins[version] = build_env(package, version, tmp)
                except CannotInstall as error:
                    print(f"cannot install: {error}")
                    envs[version] = None
                    pins[version] = []
        usable = [
            Pair(
                p.bad,
                p.fixed,
                bad_installable=envs[p.bad] is not None,
                fixed_installable=envs[p.fixed] is not None,
            )
            for p in pairs
        ]

        def run(version):
            reading, timed_out = run_in_container(check_file, envs[version])
            if timed_out:
                return Reading("cannot_test", False, reading.saw)
            return reading

        hole=next((h for h in collect_holes(package) if h.id==hole_id),None)
        rh_run,others=(make_right_hole_run(package,hole,usable[0],check_file)
                       if hole and usable else (None,[]))
        result = accept_check(source, usable, run, rh_run, others)

    for reading in result["readings"]:
        mark = "PASS" if reading["state"] == reading["wanted"] else "FAIL"
        print(
            f"{mark} {hole_id} {package}-{reading['version']} "
            f"expected={reading['wanted']} got={reading['state']} "
            f"saw={reading['saw']}"
        )
    for reason in result["reasons"]:
        print(f"REJECT {hole_id}: {reason}")
    print(
        f"Judge {hole_id}: {'ACCEPTED' if result['accepted'] else 'REJECTED'}"
    )

    out = ROOT / "results" / f"judge-{hole_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "package": package,
                "hole": hole_id,
                "check": str(check_file.relative_to(ROOT)),
                "ran_at": datetime.now(timezone.utc).isoformat(),
                "pins": pins,
                "accepted": result["accepted"],
                "reasons": result["reasons"],
                "readings": result["readings"],
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Wrote {out}")
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
