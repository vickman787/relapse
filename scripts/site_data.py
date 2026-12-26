"""Build web/data.json from results/ and OSV. No typed numbers."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.collect import collect_holes

study=json.loads((ROOT/"results"/"study.json").read_text())
removal=json.loads((ROOT/"results"/"removal.json").read_text())
demo=json.loads((ROOT/"results"/"demo.json").read_text())
accepted={}; tried=set()
for f in (ROOT/"results").glob("judge-*.json"):
    j=json.loads(f.read_text()); tried.add(j["hole"])
    if j.get("accepted"): accepted[j["hole"]]=j
names=json.loads((ROOT/"web"/"names.json").read_text())
hand={"GHSA-h5c8-rqwp-cp95","GHSA-h75v-3vvj-5mfj","GHSA-m2qf-hxjv-5gpq","GHSA-v845-jxx5-vc9f"}
walls={}
packages=sorted({j["package"] for j in
    [json.loads(f.read_text()) for f in (ROOT/"results").glob("judge-*.json")]})
order=sorted(packages,key=lambda pkg:-sum(1 for h in collect_holes(pkg) if h.id in accepted or h.id in hand))
for package in order:
    bricks=[]
    for hole in collect_holes(package):
        state="not tested"
        if hole.id in accepted or hole.id in hand: state="closed"
        elif hole.id in tried: state="tried, no trusted check"
        bricks.append({"hole":hole.id,"name":names.get(hole.id," ".join((hole.summary or hole.id).split()[:5])),
                       "summary":hole.summary,"state":state,
                       "severity":hole.severity,
                       "check":"ai" if hole.id in accepted else ("hand" if hole.id in hand else None)})
    walls[package]=bricks
data={"study":{k:study[k] for k in ("total","accepted","rejected","cannot_install","ai_calls","tokens_in","tokens_out","by_prompt")},
 "removal":{"ai_caught":sum(e["result"]=="caught" for e in removal["ai_written"]),
            "ai_total":len(removal["ai_written"]),
            "hand_caught":sum(e["result"]=="caught" for e in removal["hand_written"]),
            "hand_total":len(removal["hand_written"])},
 "walls":walls,
 "explainer":"The demo file server had one old hole. Version 1.5 closed it. "
   "In version 2.3 the check that kept files inside the public folder was gone, "
   "and the sealed container read the hole as open again. We removed this line "
   "on purpose for the demo. An AI agent asked to tidy the file kept the check "
   "5 of 5 times."}
(ROOT/"web"/"data.json").write_text(json.dumps(data,indent=1))
print({k:len(v) for k,v in walls.items()}, data["study"]["accepted"], data["removal"])
