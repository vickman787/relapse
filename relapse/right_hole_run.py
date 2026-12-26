"""Build fix-removed copy and run check, for loop and judge script."""
import tempfile
from pathlib import Path
from .collect import collect_holes
from .envs import build_env
from .right_hole import fix_commit_files, revert_fix_files
from .run import run_in_container

def others_fixed_same(package, fixed, own):
    out=[]
    for hole in collect_holes(package):
        if hole.id==own: continue
        if any(rng.fixed==fixed for rng in hole.ranges):
            out.append(hole.id)
    return out

def make_right_hole_run(package, hole, pair, check_path):
    files=fix_commit_files(getattr(hole,"fix_links",[]))
    others=others_fixed_same(package,pair.fixed,hole.id)
    def run():
        if not files:
            return None
        with tempfile.TemporaryDirectory() as tmp:
            bad_pkg,_=build_env(package,pair.bad,tmp)
            fixed_pkg,_=build_env(package,pair.fixed,tmp)
            copy,_=revert_fix_files(fixed_pkg,bad_pkg,files)
            if copy is None:
                return None
            reading,_=run_in_container(Path(check_path),copy)
            return reading
    return run, others
