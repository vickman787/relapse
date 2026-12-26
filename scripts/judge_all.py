"""Judge every AI-written check that exists, in the sealed container.

Reads study/holes.json, finds checks/ai/<package>_<hole>.py for each
hole, and judges the ones present. Writes one results file per hole.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import judge_check


def main():
    study = json.loads((ROOT / "study" / "holes.json").read_text())
    judged = []
    for entry in study["holes"]:
        slug = entry["hole"].lower().replace("-", "_")
        check = ROOT / "checks" / "ai" / f"{entry['package']}_{slug}.py"
        if not check.exists():
            continue
        code = judge_check.main(
            ["judge_check.py", entry["package"], entry["hole"], str(check)]
        )
        judged.append((entry["hole"], code == 0))
    for hole, accepted in judged:
        print(f"{hole}: {'ACCEPTED' if accepted else 'REJECTED'}")
    print(f"Judged {len(judged)} AI-written checks, "
          f"{sum(1 for _, ok in judged if ok)} accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
