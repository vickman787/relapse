"""relapse new PACKAGE HOLE: full agent loop, clear messages."""
import os, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.collect import collect_holes
from relapse.agent import AgentError, find_hole, run_loop
from relapse.collect import fetch_releases
from relapse.envs import CannotInstall, build_env
from relapse.accept import accept_check
from relapse.right_hole_run import make_right_hole_run
from relapse.run import NoDocker, build_image, run_in_container
from relapse.write import write_check

def main(argv):
    if not argv:
        print("Usage: relapse new PACKAGE HOLE_ID"); return 2
    package=argv[0]; hole_id=argv[1] if len(argv)>1 else None
    if hole_id is None:
        for hole in collect_holes(package):
            print(hole.id, hole.summary)
        return 0
    if not os.environ.get("AI_API_KEY"):
        print("No AI key. Set AI_API_KEY first."); return 2
    try:
        hole,pairs=find_hole(package,hole_id)
        build_image()
    except AgentError as error:
        print(error); return 2
    except NoDocker:
        print("Docker is not running. Start Docker, then try again."); return 2
    pair=pairs[0]
    def writer(number,last):
        code,cannot=write_check(package,hole,pair,last,try_number=number)
        if cannot:
            raise RuntimeError(cannot)
        return code
    def judge(source):
        with tempfile.TemporaryDirectory() as tmp:
            check=Path(tmp)/"check.py"; check.write_text(source)
            envs={}
            def run(version):
                if version not in envs:
                    envs[version]=build_env(package,version,tmp)[0]
                return run_in_container(check,envs[version])[0]
            rh_run,others=make_right_hole_run(package,hole,pair,check)
            return accept_check(source,pairs,run,rh_run,others)
    report=run_loop(package,hole.id,writer,judge)
    for entry in report["tries"]:
        print(f"Try {entry['try']}: {'accepted' if entry['accepted'] else '; '.join(entry['reasons'])}")
    print("Accepted." if report["accepted"] else "No trusted check. All tries saved in results/extra/.")
    return 0 if report["accepted"] else 1
if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
