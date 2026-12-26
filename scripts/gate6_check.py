"""Gate 6: run the demo check against the checked-out code, sealed.

The check comes from this repo, never from the pull request. The PR
code is mounted read-only in the container. Open fails the job.
Cannot test warns and passes.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.run import build_image, run_in_container

def main():
    build_image()
    workspace=Path.cwd()
    check=ROOT/"checks"/"demo"/"fileserver_path.py"
    reading,_=run_in_container(check, workspace)
    print(f"Relapse: {reading.state}. {reading.saw}")
    if reading.state=="open":
        print("::error::This pull request reopens an old hole. " + reading.saw)
        return 1
    if reading.state=="cannot_test":
        print("::warning::Relapse could not test this change.")
    return 0
if __name__=="__main__":
    raise SystemExit(main())
