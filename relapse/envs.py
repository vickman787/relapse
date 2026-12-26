"""Build one package environment from wheels only.

pip download with --only-binary=:all: means no setup script runs.
Partner versions are the ones pip resolves, and the exact pins are
recorded with every result, so a crash from a wrong partner is
visible instead of hidden.
"""
import subprocess
import sys
import zipfile
from pathlib import Path


class CannotInstall(Exception):
    pass


def build_env(package, version, work):
    """Return (package_dir, pins). Raises CannotInstall if no wheels."""
    folder = Path(work) / f"{package}-{version}"
    wheels = folder / "wheels"
    pkg = folder / "pkg"
    wheels.mkdir(parents=True)
    pkg.mkdir(parents=True)
    done = subprocess.run(
        [
            sys.executable, "-m", "pip", "download", "--only-binary=:all:",
            "-d", str(wheels), f"{package}=={version}",
        ],
        capture_output=True, text=True, timeout=120,
    )
    files = sorted(wheels.glob("*.whl"))
    if done.returncode != 0 or not files:
        tail = (done.stderr or done.stdout).strip().splitlines()[-3:]
        raise CannotInstall(f"{package} {version}: " + " ".join(tail))
    pins = []
    for wheel in files:
        name, _, rest = wheel.name.partition("-")
        pins.append(f"{name}=={rest.split('-')[0]}")
        with zipfile.ZipFile(wheel) as archive:
            archive.extractall(pkg)
    return pkg, sorted(pins)
