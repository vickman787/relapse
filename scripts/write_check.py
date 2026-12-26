"""Ask the writer for one check, and save the try with its record.

Usage: python scripts/write_check.py PACKAGE HOLE_ID [TRY] [REJECTION]
The check lands in checks/ai/. Nothing is edited by hand. The judge
runs later, in Docker, through scripts/judge_check.py.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from relapse import ai
from relapse.collect import collect_holes
from relapse.models import Pair
from relapse.write import write_check


def main(argv):
    package, hole_id = argv[1], argv[2]
    try_number = int(argv[3]) if len(argv) > 3 else 1
    rejection = argv[4] if len(argv) > 4 else None

    study = json.loads((ROOT / "study" / "holes.json").read_text())
    entry = next(h for h in study["holes"] if h["hole"] == hole_id)
    pair = Pair(entry["pairs"][0]["bad"], entry["pairs"][0]["fixed"])
    hole = next(h for h in collect_holes(package) if h.id == hole_id)

    cfg = ai.settings()
    print(f"model {cfg['model']} at {cfg['base_url']}")
    print(
        f"caps: {cfg['max_calls']} calls, ${cfg['max_spend']:.2f}; "
        f"so far {len(ai.past_calls())} calls, ${ai.spend_so_far():.4f}"
    )
    code, cannot = write_check(
        package, hole, pair, rejection=rejection, try_number=try_number
    )

    record_path = ROOT / "results" / f"writer-{hole_id}.json"
    record = (
        json.loads(record_path.read_text())
        if record_path.exists()
        else {"package": package, "hole": hole_id, "model": cfg["model"], "tries": []}
    )
    slug = hole_id.lower().replace("-", "_")
    check_path = ROOT / "checks" / "ai" / f"{package}_{slug}.py"
    if code:
        check_path.parent.mkdir(parents=True, exist_ok=True)
        check_path.write_text(code)
        print(f"wrote {check_path.relative_to(ROOT)} ({len(code.splitlines())} lines)")
        print(code)
    else:
        print(f"writer said cannot check: {cannot}")
    record["tries"].append(
        {
            "try": try_number,
            "at": datetime.now(timezone.utc).isoformat(),
            "rejection_given": rejection,
            "cannot_check": cannot,
            "check_file": str(check_path.relative_to(ROOT)) if code else None,
        }
    )
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2) + "\n")
    print(
        f"spend so far: {len(ai.past_calls())} calls, ${ai.spend_so_far():.4f} "
        f"of ${cfg['max_spend']:.2f}"
    )
    return 0 if code else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
