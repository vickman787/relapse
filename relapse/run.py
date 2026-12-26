"""Runner: run one check in the sealed container, and nowhere else.

If Docker is not there, stop. Never fall back to running a check
directly on the host.
"""
import json
import shutil
import subprocess
import uuid
from pathlib import Path

from .models import Reading

ROOT = Path(__file__).resolve().parent.parent
IMAGE = "relapse-sandbox"
MAX_OUTPUT = 10 * 1024


class NoDocker(Exception):
    pass


def build_image():
    if shutil.which("docker") is None:
        raise NoDocker("Docker is not here. Checks never run on the host.")
    subprocess.run(
        ["docker", "build", "-t", IMAGE, str(ROOT / "sandbox")], check=True
    )


def parse_output(text):
    """Read only the last line, checked strictly. At most 10 KB."""
    if len(text.encode()) > MAX_OUTPUT:
        return Reading("cannot_test", False, "Check printed too much.")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return Reading("cannot_test", False, "Check printed nothing.")
    try:
        data = json.loads(lines[-1])
    except json.JSONDecodeError:
        return Reading("cannot_test", False, "Check gave no clear answer.")
    if data.get("state") not in ("open", "closed", "cannot_test"):
        return Reading("cannot_test", False, "Check gave no clear answer.")
    return Reading(
        state=data["state"],
        control=data["state"] != "cannot_test",
        saw=str(data.get("saw", ""))[:300],
    )


def run_in_container(check_path, package_dir, timeout_s=30):
    """One check, one unpacked package, no internet, read only.

    Returns (Reading, timed_out). A crash or a time limit is
    "cannot_test", never "open".
    """
    if shutil.which("docker") is None:
        raise NoDocker("Docker is not here. Checks never run on the host.")
    name = f"relapse-{uuid.uuid4().hex[:12]}"
    command = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none", "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--user", "65534:65534", "--pids-limit", "64",
        "--memory", "256m", "--cpus", "1",
        "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONPATH=/pkg",
        "-v", f"{package_dir}:/pkg:ro",
        "-v", f"{check_path}:/check.py:ro",
        # The image entrypoint is already: python /run_check.py
        IMAGE, "/check.py",
    ]
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout_s
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return Reading("cannot_test", False, "Stopped by the time limit."), True
    return parse_output(done.stdout), False
