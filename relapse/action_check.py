"""Gate 6 Action: base vs pull request, checks from base only."""
import json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.judge import scan_check
from relapse.run import build_image, run_in_container

def verdict(base, change):
    if change=="cannot_test":
        return False, "Not tested. We cannot say it is safe."
    if base=="closed" and change=="open":
        return False, "This change opens an old hole again."
    if base=="open" and change=="open":
        return False, "This old hole is already open on main. This change did not cause it."
    if base=="open" and change=="closed":
        return True, "This change closes an old hole."
    return True, "Old holes are still closed."

def main():
    base=Path(os.environ.get("RELAPSE_BASE","base")).resolve()
    change=Path(os.environ.get("RELAPSE_CHANGE","change")).resolve()
    holes=sorted((base/".relapse"/"holes").glob("*.json"))
    if not holes:
        print("::error::No saved holes in .relapse/holes on the base commit.")
        return 1
    build_image()
    ok=True
    summary=[]
    for hole_file in holes:
        hole=json.loads(hole_file.read_text())
        check=base/".relapse"/"checks"/hole["check"]
        problems=scan_check(check.read_text())
        if problems:
            print(f"::error::{hole['name']}: check rejected by scan: {problems}")
            ok=False; continue
        base_reading,_=run_in_container(check, base)
        change_reading,_=run_in_container(check, change)
        passed,message=verdict(base_reading.state, change_reading.state)
        print(f"Relapse: {hole['name']}: base {base_reading.state}, "
              f"change {change_reading.state}. {message} {change_reading.saw}")
        summary.append(f"## {hole['name']}\n\n{message}\n\nSeen: {change_reading.saw}\n\n"
                       f"Missing lines:\n\n```\n"+"\n".join(hole.get("fix_lines",[]))+"\n```\n")
        ok=ok and passed
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("\n".join(summary))
    return 0 if ok else 1
if __name__=="__main__":
    raise SystemExit(main())
