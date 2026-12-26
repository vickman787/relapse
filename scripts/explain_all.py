"""AI explainer for demo + 8 accepted holes. Owner approved 9 calls."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.explain import explain
from relapse.collect import collect_holes
from relapse.models import Pair
from types import SimpleNamespace
out=ROOT/"results"/"explain"; out.mkdir(exist_ok=True)
demo=explain("relapse-demo",SimpleNamespace(id="demo",summary="A file name could lead outside the public folder."),Pair("1.4","1.5"),
  ["A file name leading outside the public folder was served."],
  ["    check_inside(PUBLIC, path)"])
(out/"demo.json").write_text(json.dumps(demo,indent=1))
print("demo",demo.get("source"))
for f in sorted((ROOT/"results").glob("judge-*.json")):
    j=json.loads(f.read_text())
    if not j.get("accepted"): continue
    study=json.loads((ROOT/"study"/"holes.json").read_text())
    entry=next((h for h in study["holes"] if h["hole"]==j["hole"]),{})
    pair=(entry.get("pairs") or [{"bad":"","fixed":""}])[0]
    hole=next(h for h in collect_holes(j["package"]) if h.id==j["hole"])
    result=explain(j["package"],hole,
        Pair(pair.get("bad",""),pair.get("fixed","")),
        [r.get("saw","") for r in j.get("readings",[])][:3])
    name=f"{j['package']}-{j['hole']}.json"
    (out/name).write_text(json.dumps(result,indent=1))
    print(name,result.get("source"))
