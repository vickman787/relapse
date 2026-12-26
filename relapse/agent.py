"""Agent loop: writer proposes, judge decides, at most 3 tries.

Each try is saved as its own file. A finished run goes to
results/extra/ and never changes results/study.json.
"""
import json, os, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

class AgentError(Exception):
    pass

def run_loop(package, hole_id, writer, judge, out_dir=None):
    """writer(try_number, last_rejection) -> source or None.
    judge(source) -> {accepted, reasons}. Returns report dict."""
    run_id=os.environ.get("GITHUB_RUN_ID") or time.strftime("%Y%m%dT%H%M%S")
    out=Path(out_dir or ROOT/"results"/"extra"/f"{package}-{hole_id}"/str(run_id))
    out.mkdir(parents=True,exist_ok=True)
    last=None; tries=[]
    for number in (1,2,3):
        try:
            source=writer(number,last)
        except Exception as error:
            tries.append({"try":number,"accepted":False,
                          "reasons":[f"writer failed: {error}"]})
            last=f"writer failed: {error}"; continue
        if not source:
            tries.append({"try":number,"accepted":False,
                          "reasons":["writer gave no check"]})
            last="writer gave no check"; continue
        (out/f"try{number}.py").write_text(source)
        try:
            result=judge(source)
        except Exception as error:
            result={"accepted":False,"reasons":[f"runner crash: {error}"]}
        entry={"try":number,"accepted":bool(result.get("accepted")),
               "reasons":result.get("reasons",[])}
        tries.append(entry)
        (out/f"try{number}.json").write_text(json.dumps(entry,indent=1))
        if entry["accepted"]:
            break
        last="; ".join(entry["reasons"])
    report={"package":package,"hole":hole_id,"tries":tries,
            "accepted":bool(tries and tries[-1]["accepted"])}
    (out/"report.json").write_text(json.dumps(report,indent=1))
    return report

def find_hole(package, hole_id):
    from .collect import collect_holes, fetch_releases, pick_pairs
    holes=collect_holes(package)
    if not holes:
        raise AgentError(f"We could not find that package: {package}")
    if not hole_id:
        names=", ".join(h.id for h in holes[:20])
        raise AgentError(f"Give a hole ID. Holes for {package}: {names}")
    hole=next((h for h in holes if h.id==hole_id or hole_id in h.aliases),None)
    if hole is None:
        raise AgentError(f"Unknown hole {hole_id} for {package}.")
    pairs=pick_pairs(hole, fetch_releases(package))
    if not pairs:
        raise AgentError(f"No fixed version with a wheel for {hole_id}.")
    return hole,pairs
