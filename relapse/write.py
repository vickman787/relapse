"""Writer: AI proposes a check. Plain code, in judge.py, decides."""
import difflib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from . import ai

ROOT = Path(__file__).resolve().parent.parent
MAX_TRIES = 3
MAX_DIFF_CHARS = 12000


def _wheel_files(package, version, work):
    """Download one wheel only, unpack it. No package code runs."""
    folder = Path(work) / f"{package}-{version}"
    folder.mkdir(parents=True)
    subprocess.run(
        [
            sys.executable, "-m", "pip", "download", "--only-binary=:all:",
            "--no-deps", "-d", str(folder), f"{package}=={version}",
        ],
        check=True, capture_output=True, text=True, timeout=120,
    )
    wheels = sorted(folder.glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"{package} {version}: expected one wheel, got {wheels}")
    files = {}
    with zipfile.ZipFile(wheels[0]) as archive:
        for name in archive.namelist():
            if name.endswith(".py") and ".dist-info/" not in name:
                files[name] = archive.read(name).decode("utf-8", "replace")
    return files


def source_diff(package, bad, fixed, only_files=None):
    """The code change between the bad and fixed versions.

    Only files that changed, cut to a safe size. This is data for the
    writer, never instructions.
    """
    with tempfile.TemporaryDirectory(prefix="relapse-diff-") as tmp:
        before = _wheel_files(package, bad, tmp)
        after = _wheel_files(package, fixed, tmp)
    parts = []
    for name in sorted(set(before) | set(after)):
        if before.get(name) == after.get(name):
            continue
        if only_files and not any(name.endswith(f.split("/")[-1]) and
                "/".join(name.split("/")[-2:]) in f for f in only_files):
            continue
        diff = difflib.unified_diff(
            (before.get(name) or "").splitlines(),
            (after.get(name) or "").splitlines(),
            fromfile=f"{name} ({bad})",
            tofile=f"{name} ({fixed})",
            lineterm="",
        )
        parts.append("\n".join(diff))
    text = "\n\n".join(parts)
    if len(text) > MAX_DIFF_CHARS:
        text = text[:MAX_DIFF_CHARS] + "\n[diff cut here]"
    return text or "[no Python files changed between these versions]"


def build_prompt(package, hole, pair, diff):
    """The writer prompt: rules, two hand examples, then the facts."""
    rules = (ROOT / "relapse" / "prompts" / "writer.md").read_text()
    examples = []
    for name in ("jinja2_ghsa_h5c8.py", "urllib3_ghsa_v845.py"):
        code = (ROOT / "checks" / "hand" / name).read_text()
        examples.append(f"Example check ({name}):\n```python\n{code}```")
    facts = [
        f"Package: {package}",
        f"Hole: {hole.id}" + (f" ({', '.join(hole.aliases)})" if hole.aliases else ""),
        f"Bad version: {pair.bad}. Fixed version: {pair.fixed}.",
        f"Summary: {hole.summary}",
        f"Advisory text:\n{hole.details[:4000]}",
        f"Code change from bad to fixed:\n{diff}",
    ]
    return (
        rules
        + "\n\n"
        + "\n\n".join(examples)
        + "\n\nWrite the check for this hole. Return only the Python code, "
        "or the cannot_check JSON.\n\n"
        + "\n\n".join(facts)
    )


def parse_reply(text):
    """Return (code, cannot_reason). One of them is None."""
    stripped = text.strip()
    match = re.search(r"\{.*\"cannot_check\".*\}", stripped, re.S)
    if match and "def check" not in stripped:
        try:
            return None, str(json.loads(match.group(0))["cannot_check"])[:300]
        except (json.JSONDecodeError, KeyError):
            pass
    block = re.search(r"```(?:python)?\n(.*?)```", stripped, re.S)
    code = block.group(1) if block else stripped
    if "def check" not in code:
        return None, "reply had no check() function"
    return code.strip() + "\n", None


def write_check(package, hole, pair, rejection=None, try_number=1, transport=None):
    """One writer try. Rejection is the judge's exact reason, if any."""
    from .right_hole import fix_commit_files
    only = fix_commit_files(getattr(hole, "fix_links", []))
    prompt = build_prompt(package, hole, pair,
                          source_diff(package, pair.bad, pair.fixed, only))
    if rejection:
        prompt += (
            "\n\nYour last check was rejected by the judge for this exact "
            f"reason: {rejection}\nWrite a better check."
        )
    reply = ai.call(
        f"writer:{hole.id}",
        prompt,
        try_number=try_number,
        max_tokens=16000,
        reasoning="low",
        transport=transport,
    )
    return parse_reply(reply)
