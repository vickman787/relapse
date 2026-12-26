"""Tracer: find the change that removed the fix lines.

Plain code, no AI. If the change cannot be found, say so.
Never guess.
"""
import subprocess
from pathlib import Path


def _git(repo, *args):
    done = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True
    )
    return done.stdout.strip()


def find_removal(repo, needle):
    """The newest commit where a line with `needle` disappeared.

    Returns {commit, subject, date} or None.
    """
    repo = Path(repo)
    log = _git(repo, "log", "--format=%H%x09%ad%x09%s", "--date=short",
               "-S", needle, "--", ".")
    if not log:
        return None
    for line in log.splitlines():
        commit, date, subject = line.split("\t", 2)
        diff = _git(repo, "show", "--format=", commit)
        removed = [
            row[1:].strip() for row in diff.splitlines()
            if row.startswith("-") and not row.startswith("---")
        ]
        if any(needle in row for row in removed):
            return {"commit": commit, "date": date, "subject": subject,
                    "removed_lines": [r for r in removed if needle in r]}
    return None


def restore_line(source, needle, after):
    """Put a missing line back after the first line containing `after`.

    The line may still exist elsewhere in the file, for example in a
    second function. What matters is the place it is missing from.
    Returns the new source, or None if it cannot be placed safely.
    """
    lines = source.splitlines()
    for index, line in enumerate(lines):
        if after in line:
            following = lines[index + 1] if index + 1 < len(lines) else ""
            if needle in following:
                return source
            indent = line[: len(line) - len(line.lstrip())]
            lines.insert(index + 1, indent + needle)
            return "\n".join(lines) + "\n"
    return None
