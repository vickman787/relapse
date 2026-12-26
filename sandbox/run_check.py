"""Runs one check file and prints one line of JSON. Usage: python run_check.py CHECK.py"""
import json
import sys
import traceback


def main(path):
    try:
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        namespace = {"__name__": "relapse_check", "__file__": path}
        exec(compile(source, path, "exec"), namespace)
        result = namespace["check"]()
        if result["control"] is not True:
            result = {"state": "cannot_test", "saw": "Normal use did not work: " + str(result.get("saw",""))[:200]}
        elif result["state"] not in ("open", "closed"):
            result = {"state": "cannot_test", "saw": "The check gave no clear answer."}
    except Exception as error:
        frames = traceback.extract_tb(error.__traceback__)
        where = ""
        if frames:
            spots = [
                f"{f.filename.rsplit('/', 1)[-1]}:{f.lineno}" for f in frames[-3:]
            ]
            where = " at " + " > ".join(spots)
        result = {
            "state": "cannot_test",
            "saw": f"{type(error).__name__}: {error}{where}",
        }
    print(json.dumps({"state": result["state"], "saw": str(result["saw"])[:300]}))


if __name__ == "__main__":
    main(sys.argv[1])
