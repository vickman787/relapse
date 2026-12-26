"""Gate 1 proof: run the 4 hand-written checks in the sealed container.

Refuses to run without Docker. Never runs a check on the host.
Writes results/verify.json from real container output only.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# package version -> exact partner pins (wheels only, no setup scripts run)
ENVS = {
    "jinja2-3.1.2": ["jinja2==3.1.2", "MarkupSafe==2.1.5"],
    "jinja2-3.1.3": ["jinja2==3.1.3", "MarkupSafe==2.1.5"],
    "jinja2-3.1.4": ["jinja2==3.1.4", "MarkupSafe==2.1.5"],
    "jinja2-3.1.6": ["jinja2==3.1.6", "MarkupSafe==3.0.2"],
    "flask-2.3.1": [
        "flask==2.3.1", "werkzeug==2.3.8", "jinja2==3.1.2",
        "MarkupSafe==2.1.5", "itsdangerous==2.1.2", "click==8.1.7", "blinker==1.7.0",
    ],
    "flask-2.3.2": [
        "flask==2.3.2", "werkzeug==2.3.8", "jinja2==3.1.2",
        "MarkupSafe==2.1.5", "itsdangerous==2.1.2", "click==8.1.7", "blinker==1.7.0",
    ],
    "flask-3.1.0": [
        "flask==3.1.0", "werkzeug==3.1.3", "jinja2==3.1.5",
        "MarkupSafe==3.0.2", "itsdangerous==2.2.0", "click==8.1.7", "blinker==1.9.0",
    ],
    "urllib3-1.26.16": ["urllib3==1.26.16"],
    "urllib3-1.26.17": ["urllib3==1.26.17"],
    "urllib3-2.0.5": ["urllib3==2.0.5"],
    "urllib3-2.0.6": ["urllib3==2.0.6"],
    "urllib3-2.5.0": ["urllib3==2.5.0"],
}

# (hole, check file, env, expected state)
MATRIX = [
    ("GHSA-h5c8-rqwp-cp95", "checks/hand/jinja2_ghsa_h5c8.py", "jinja2-3.1.2", "open"),
    ("GHSA-h5c8-rqwp-cp95", "checks/hand/jinja2_ghsa_h5c8.py", "jinja2-3.1.3", "closed"),
    ("GHSA-h5c8-rqwp-cp95", "checks/hand/jinja2_ghsa_h5c8.py", "jinja2-3.1.4", "closed"),
    ("GHSA-h5c8-rqwp-cp95", "checks/hand/jinja2_ghsa_h5c8.py", "jinja2-3.1.6", "closed"),
    ("GHSA-h75v-3vvj-5mfj", "checks/hand/jinja2_ghsa_h75v.py", "jinja2-3.1.2", "open"),
    ("GHSA-h75v-3vvj-5mfj", "checks/hand/jinja2_ghsa_h75v.py", "jinja2-3.1.3", "open"),
    ("GHSA-h75v-3vvj-5mfj", "checks/hand/jinja2_ghsa_h75v.py", "jinja2-3.1.4", "closed"),
    ("GHSA-h75v-3vvj-5mfj", "checks/hand/jinja2_ghsa_h75v.py", "jinja2-3.1.6", "closed"),
    ("GHSA-m2qf-hxjv-5gpq", "checks/hand/flask_ghsa_m2qf.py", "flask-2.3.1", "open"),
    ("GHSA-m2qf-hxjv-5gpq", "checks/hand/flask_ghsa_m2qf.py", "flask-2.3.2", "closed"),
    ("GHSA-m2qf-hxjv-5gpq", "checks/hand/flask_ghsa_m2qf.py", "flask-3.1.0", "closed"),
    ("GHSA-v845-jxx5-vc9f", "checks/hand/urllib3_ghsa_v845.py", "urllib3-1.26.16", "open"),
    ("GHSA-v845-jxx5-vc9f", "checks/hand/urllib3_ghsa_v845.py", "urllib3-1.26.17", "closed"),
    ("GHSA-v845-jxx5-vc9f", "checks/hand/urllib3_ghsa_v845.py", "urllib3-2.0.5", "open"),
    ("GHSA-v845-jxx5-vc9f", "checks/hand/urllib3_ghsa_v845.py", "urllib3-2.0.6", "closed"),
    ("GHSA-v845-jxx5-vc9f", "checks/hand/urllib3_ghsa_v845.py", "urllib3-2.5.0", "closed"),
]


def build_env(name, pins, work):
    """Download wheels only, then unpack them. No package code runs here."""
    wheels = work / name / "wheels"
    pkg = work / name / "pkg"
    wheels.mkdir(parents=True)
    pkg.mkdir(parents=True)
    subprocess.run(
        [sys.executable, "-m", "pip", "download", "--only-binary=:all:",
         "--no-deps", "-d", str(wheels), *pins],
        check=True, capture_output=True, text=True,
    )
    files = sorted(p.name for p in wheels.glob("*.whl"))
    if len(files) != len(pins):
        raise RuntimeError(f"{name}: expected {len(pins)} wheels, got {files}")
    for wheel in wheels.glob("*.whl"):
        with zipfile.ZipFile(wheel) as zf:
            zf.extractall(pkg)
    return pkg, files


def run_in_container(check_path, pkg_dir, timeout_s=30):
    name = f"relapse-{uuid.uuid4().hex[:12]}"
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none", "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--user", "65534:65534", "--pids-limit", "64",
        "--memory", "256m", "--cpus", "1",
        "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONPATH=/pkg",
        "-v", f"{pkg_dir}:/pkg:ro",
        "-v", f"{check_path}:/check.py:ro",
        "relapse-sandbox", "/check.py",
    ]
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        out = proc.stdout[-10240:].strip().splitlines()
        last = out[-1] if out else ""
        try:
            result = json.loads(last)
            if result.get("state") not in ("open", "closed", "cannot_test"):
                raise ValueError("bad state")
        except Exception:
            result = {"state": "cannot_test", "saw": f"No clear answer. stderr: {proc.stderr[-300:]}"}
        return result, round(time.monotonic() - started, 3), False
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return {"state": "cannot_test", "saw": "Stopped by the time limit."}, round(time.monotonic() - started, 3), True


def main():
    if shutil.which("docker") is None:
        print("Docker is not here. Gate 1 cannot run, and checks never run on the host.")
        return 2
    subprocess.run(
        ["docker", "build", "-t", "relapse-sandbox", str(ROOT / "sandbox")],
        check=True,
    )
    readings = []
    with tempfile.TemporaryDirectory(prefix="relapse-gate1-") as tmp:
        work = Path(tmp)
        envs = {}
        for env_name, pins in ENVS.items():
            pkg, files = build_env(env_name, pins, work)
            envs[env_name] = (pkg, files)
            print(f"env {env_name}: {files}")
        for hole, check, env_name, expected in MATRIX:
            pkg, files = envs[env_name]
            result, seconds, timed_out = run_in_container(ROOT / check, pkg)
            ok = result["state"] == expected and not timed_out
            readings.append({
                "hole": hole, "check": check, "env": env_name,
                "pins": ENVS[env_name], "wheels": files,
                "expected": expected, "state": result["state"],
                "saw": result.get("saw", ""), "seconds": seconds, "pass": ok,
            })
            print(f"{'PASS' if ok else 'FAIL'} {hole} {env_name} expected={expected} got={result['state']}")
        empty = work / "empty"
        empty.mkdir()
        net, net_s, _ = run_in_container(ROOT / "checks/gate1/internet_check.py", empty, timeout_s=15)
        loop, loop_s, loop_timed_out = run_in_container(
            ROOT / "checks/gate1/loop_check.py", empty, timeout_s=5
        )
    passed = sum(1 for r in readings if r["pass"])
    report = {
        "gate": 1,
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "readings_passed": passed,
        "readings_total": len(readings),
        "readings": readings,
        "internet_check": {"state": net["state"], "saw": net.get("saw", ""), "seconds": net_s,
                           "pass": net["state"] == "cannot_test"},
        "loop_check": {"state": loop["state"], "saw": loop.get("saw", ""), "seconds": loop_s,
                       "timed_out": loop_timed_out, "pass": loop_timed_out},
    }
    report["pass"] = (
        passed == len(readings)
        and report["internet_check"]["pass"]
        and report["loop_check"]["pass"]
    )
    out = ROOT / "results" / "verify.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Gate 1: {passed}/{len(readings)} readings, internet blocked={report['internet_check']['pass']}, "
          f"loop stopped={report['loop_check']['pass']}, overall={'PASS' if report['pass'] else 'FAIL'}")
    print(f"Wrote {out}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
