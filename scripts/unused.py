"""Accepted checks on versions the writer and judge did not use.

For each accepted check, pick one older affected version and one
newer fixed version from OSV ranges, neither the bad nor fixed pair
version. Run in the sealed container. Match means open on affected,
closed on fixed, as OSV says. Writes results/unused.json.
"""
import json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.collect import collect_holes, fetch_releases, is_affected
from relapse.envs import CannotInstall, build_env
from relapse.run import NoDocker, build_image, run_in_container
from packaging.version import Version

def main():
    try: build_image()
    except NoDocker as e: print(e); return 2
    study=json.loads((ROOT/"study"/"holes.json").read_text())
    pairs={h["hole"]:(h["package"],h["pairs"][0]) for h in study["holes"]}
    rows=[]; matched=0; total=0
    with tempfile.TemporaryDirectory(prefix="relapse-unused-") as tmp:
        for jf in sorted((ROOT/"results").glob("judge-*.json")):
            j=json.loads(jf.read_text())
            if not j.get("accepted"): continue
            hole=j["hole"]; package,pair=pairs[hole]
            holes=collect_holes(package)
            rec=next((h for h in holes if h.id==hole or hole in h.aliases),None)
            releases=fetch_releases(package)
            versions=sorted([v for v,i in releases.items() if i["wheel"] and not i["yanked"]],key=Version)
            used={pair["bad"],pair["fixed"]}
            affected=[v for v in versions if v not in used and rec and is_affected(rec,v)]
            fixed=[v for v in versions if v not in used and rec and not is_affected(rec,v) and Version(v)>Version(pair["fixed"])]
            picks=[]
            if affected: picks.append((affected[-1],"open"))
            if fixed: picks.append((fixed[0],"closed"))
            slug=hole.lower().replace("-","_")
            check=ROOT/f"checks/ai/{package}_{slug}.py"
            for version,want in picks:
                total+=1
                row={"package":package,"hole":hole,"version":version,"osv_says":want}
                try:
                    pkg,pins=build_env(package,version,Path(tmp)/f"{hole}-{version}")
                    reading,_=run_in_container(check,pkg)
                    row["check_said"]=reading.state; row["saw"]=reading.saw; row["pins"]=pins
                    row["match"]=reading.state==want
                except CannotInstall as e:
                    row["check_said"]="cannot_install"; row["match"]=False; row["reason"]=str(e)
                matched+=row["match"]; rows.append(row)
                print(package,hole,version,"osv",want,"check",row["check_said"],"match",row["match"])
    out={"ran_at":datetime.now(timezone.utc).isoformat(),"matched":matched,"total":total,
         "summary":f"{matched} of {total}","rows":rows}
    (ROOT/"results"/"unused.json").write_text(json.dumps(out,indent=1))
    print("Unused versions:",out["summary"])
    return 0
if __name__=="__main__": raise SystemExit(main())
