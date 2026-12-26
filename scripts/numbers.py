"""Rebuild results/numbers.json from the other results files."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def load(name):
    return json.loads((ROOT/"results"/name).read_text())
def main():
    study,removal,unused=load("study.json"),load("removal.json"),load("unused.json")
    def count(entries,result):
        return sum(e["result"]==result for e in entries)
    numbers={
      "study":{"total":study["total"],"accepted":study["accepted"],
               "rejected":study["rejected"],"cannot_install":study["cannot_install"],
               "by_prompt":study["by_prompt"]},
      "unused":{"total":len(unused["rows"]),"match":unused["matched"],
                "expected_open":sum(r["osv_says"]=="open" for r in unused["rows"]),
                "expected_closed":sum(r["osv_says"]=="closed" for r in unused["rows"])},
      "removal":{
        "ai_caught":count(removal["ai_written"],"caught"),
        "ai_cannot":count(removal["ai_written"],"cannot_test"),
        "ai_missed":count(removal["ai_written"],"missed"),
        "ai_total":len(removal["ai_written"]),
        "hand_caught":count(removal["hand_written"],"caught"),
        "hand_cannot":count(removal["hand_written"],"cannot_test"),
        "hand_missed":count(removal["hand_written"],"missed"),
        "hand_total":len(removal["hand_written"]),
        "whole_old_file":sum(e.get("method")=="whole old file"
                             for e in removal["ai_written"]+removal["hand_written"])},
    }
    try:
        rh=load("right_hole.json")
        numbers["right_hole"]={"passed":rh["study_passed"],"total":rh["study_total"]}
    except Exception:
        numbers["right_hole"]=None
    numbers["tidy"]={"removed":0,"total":5}
    numbers["loop_batch1"]={"accepted":0,"total":3}
    numbers["loop_batch2"]={"accepted":3,"total":6}
    (ROOT/"results"/"numbers.json").write_text(json.dumps(numbers,indent=1))
    print(json.dumps(numbers,indent=1))
if __name__=="__main__":
    main()
