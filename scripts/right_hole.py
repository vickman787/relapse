"""Run right-hole test on 8 accepted study checks + f9vj case."""
import json, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from relapse.collect import collect_holes
from relapse.envs import build_env
from relapse.right_hole import fix_commit_files, revert_fix_files, right_hole_verdict
from relapse.run import build_image, run_in_container

def check_file(package,hole):
    slug=hole.lower().replace('-','_')
    return ROOT/'checks'/'ai'/f"{package}_{slug}.py"

def others_fixed_same(package,fixed,own):
    out=[]
    for hole in collect_holes(package):
        if hole.id==own: continue
        for rng in hole.ranges:
            if rng.fixed==fixed: out.append(hole.id)
    return out

def run_one(package,hole_id,bad,fixed,check):
    hole=next(h for h in collect_holes(package) if h.id==hole_id)
    files=fix_commit_files(hole.fix_links)
    others=others_fixed_same(package,fixed,hole_id)
    if not files:
        ok,note=right_hole_verdict(None,others)
        return {"package":package,"hole":hole_id,"ok":ok,"note":note,
                "fix_files":files,"others_same_version":others}
    with tempfile.TemporaryDirectory() as tmp:
        bad_pkg,_=build_env(package,bad,tmp)
        fixed_pkg,_=build_env(package,fixed,tmp)
        copy,reverted=revert_fix_files(fixed_pkg,bad_pkg,files)
        if copy is None:
            ok,note=right_hole_verdict(None,others)
            return {"package":package,"hole":hole_id,"ok":ok,"note":note,
                    "fix_files":files,"reverted":[]}
        reading,_=run_in_container(check,copy)
        ok,note=right_hole_verdict(reading,others)
        return {"package":package,"hole":hole_id,"ok":ok,"note":note,
                "state":reading.state,"control":reading.control,
                "saw":reading.saw,"fix_files":files,"reverted":reverted}

def main():
    build_image()
    study=json.load(open(ROOT/'results'/'study.json'))
    rows=[]
    for entry in study['holes']:
        if entry['result']!='accepted': continue
        pair=entry['pairs'][0]
        row=run_one(entry['package'],entry['hole'],pair['bad'],pair['fixed'],
                    check_file(entry['package'],entry['hole']))
        print(row['package'],row['hole'],row['ok'],row['note'])
        rows.append(row)
    # qccp: lines chosen by hand, reviewer method
    import re, shutil
    with tempfile.TemporaryDirectory() as tmp:
        fixed_pkg,_=build_env('urllib3','2.7.0',tmp)
        copy=Path(tmp)/'copy'; shutil.copytree(fixed_pkg,copy)
        target=copy/'urllib3'/'connectionpool.py'
        text=target.read_text()
        pattern=re.compile(r"            # Strip headers marked as unsafe.*?                headers = new_headers\n",re.S)
        if len(pattern.findall(text))!=1:
            raise SystemExit("qccp block not found exactly once")
        target.write_text(pattern.sub("",text))
        reading,_=run_in_container(check_file('urllib3','GHSA-qccp-gfcp-xxvc'),copy)
        for row in rows:
            if row['hole']=='GHSA-qccp-gfcp-xxvc':
                row.update(ok=reading.state=='open' and reading.control,
                           note='open again, lines chosen by hand',
                           method='lines chosen by hand',
                           state=reading.state,control=reading.control)
                print('qccp hand',row['ok'],reading.state)
    f9vj=run_one('werkzeug','GHSA-f9vj-2wh5-fj8j','3.0.5','3.0.6',
                 ROOT/'results'/'extra'/'werkzeug-GHSA-f9vj-2wh5-fj8j'/'try2.py')
    print('f9vj case',f9vj['ok'],f9vj['note'])
    out={"study":rows,"f9vj_case":f9vj,
         "study_passed":sum(1 for r in rows if r['ok']),"study_total":len(rows)}
    (ROOT/'results'/'right_hole.json').write_text(json.dumps(out,indent=1))
    return 0
if __name__=='__main__':
    raise SystemExit(main())
