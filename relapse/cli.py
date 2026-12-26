"""The relapse command. Thin wrappers over the scripts in scripts/.

Only built commands appear in help. study, numbers and fix are not
built yet, so they are not listed.
"""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMMANDS = {
    "verify": ("scripts/gate1_verify.py", "Run the 16 hand readings in the sealed container"),
    "check": ("scripts/judge_all.py", "Judge every saved AI-written check"),
    "demo": ("scripts/demo_verify.py", "Prove the demo comeback and the restored line"),
    "removal": ("scripts/removal.py", "Delete the fix from a copy of the newest package, run the check"),
    "tidy": ("scripts/tidy_test.py", "Ask a coding agent to tidy the demo, 5 fresh runs"),
    "numbers": ("scripts/numbers.py", "Rebuild results/numbers.json from results"),
    "new": ("scripts/agent_run.py", "Ask AI to write a check: relapse new PACKAGE HOLE"),
}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("usage: relapse <command> [args]")
        print()
        for name, (_, about) in COMMANDS.items():
            print(f"  {name:<8} {about}")
        return 0
    name, rest = argv[0], argv[1:]
    if name not in COMMANDS:
        print(f"relapse: no command called {name!r}. Try: relapse --help")
        return 2
    script = ROOT / COMMANDS[name][0]
    sys.argv = [str(script)] + rest
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as stop:
        return int(stop.code or 0)
    except Exception as error:  # plain message, no traceback for users
        print(f"relapse {name}: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
