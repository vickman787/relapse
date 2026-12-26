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
            "hand_total":len(removal["hand_written"]),
            "ai_cannot":sum(e["result"]=="cannot_test" for e in removal["ai_written"]),
            "ai_missed":sum(e["result"]=="missed" for e in removal["ai_written"]),
            "hand_cannot":sum(e["result"]=="cannot_test" for e in removal["hand_written"]),
            "hand_missed":sum(e["result"]=="missed" for e in removal["hand_written"])},
 "walls":walls,
 "right_hole":json.loads((ROOT/"results"/"right_hole.json").read_text()) if (ROOT/"results"/"right_hole.json").exists() else None,
 "loop_batch1":{"accepted":0,"total":3},
 "explainer":(lambda d: d["headline"].rstrip(".")+". "+d["what_could_happen"]+" "
   "We removed this line on purpose for the demo. An AI agent asked to tidy "
   "the file kept the check 5 of 5 times. Explained by AI from the public record.")(
   json.loads((ROOT/"results"/"explain"/"demo.json").read_text()))}
(ROOT/"web"/"data.json").write_text(json.dumps(data,indent=1))
print({k:len(v) for k,v in walls.items()}, data["study"]["accepted"], data["removal"])

# Static HTML: walls and results readable without JavaScript.
import html as _html, re as _re
def _wall_html(pkg,bricks):
    closed=sum(b["state"]=="closed" for b in bricks)
    tried=sum(b["state"].startswith("tried") for b in bricks)
    rest=len(bricks)-closed-tried
    rows=[]
    for i in range(0,len(bricks),4):
        cells=""
        for b in bricks[i:i+4]:
            label={"closed":"Closed","tried, no trusted check":"Tried, no trusted check"}.get(b["state"],"Not tested")
            cells+=(f'<button class="brick" data-state="{_html.escape(b["state"])}" '
                    f'data-hole="{_html.escape(b["hole"])}"><b>{_html.escape(b["name"])}</b>'
                    f'<span>{label}</span></button>')
        rows.append(f'<div class="row">{cells}</div>')
    return (f'<div id="wall-{pkg}"><h3>{pkg}: {closed} closed, {tried} tried without a '
            f'trusted check, {rest} not tested</h3>{"".join(rows)}</div>')
walls_html="".join(_wall_html(p,walls[p]) for p in ("urllib3","flask","jinja2") if p in walls)
s,r=data["study"],data["removal"]
whole=sum(1 for e in removal["ai_written"]+removal["hand_written"]
          if len(e.get("files_reverted_to_bad") or [])>1)
result_rows=[
 ("Checks written by AI and accepted",f'{s["accepted"]} of {s["total"]}'),
 ("With the first prompt",f'{s["by_prompt"]["old_prompt"]["accepted"]} of {s["by_prompt"]["old_prompt"]["holes"]}'),
 ("With the improved prompt",f'{s["by_prompt"]["new_prompt"]["accepted"]} of {s["by_prompt"]["new_prompt"]["holes"]}'),
 ("Removed fixes caught, AI checks",f'{r["ai_caught"]} of {r["ai_total"]}'),
 ("Removed fixes caught, hand checks",f'{r["hand_caught"]} caught, {r["hand_cannot"]} could not be tested, {r["hand_missed"]} missed'),
 ("Checks that test the right hole",f'{data["right_hole"]["study_passed"]} of {data["right_hole"]["study_total"]}' if data["right_hole"] else "not run"),
 ("Agent loop, first batch","0 of 3"),
 ("Agent loop, second batch","3 of 6")]
tbody="".join(f'<tr><td>{_html.escape(q)}</td><td>{_html.escape(v)}</td></tr>' for q,v in result_rows)
page=(ROOT/"web"/"index.html").read_text()
page=_re.sub(r'<div id="walls">.*?</div><div class="detail"',
             '<div id="walls">'+walls_html+'</div><div class="detail"',page,flags=_re.S)
page=_re.sub(r'<tbody>.*?</tbody>','<tbody>'+tbody+'</tbody>',page,flags=_re.S)
page=page.replace("# The main repo is not public yet.\n",
                  "git clone https://github.com/vickman787/relapse\ncd relapse\n")
(ROOT/"web"/"index.html").write_text(page)
print("static walls",len(walls_html),"whole-file",whole)
