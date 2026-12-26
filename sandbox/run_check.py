"""Runs one check file and prints one line of JSON. Usage: python run_check.py CHECK.py"""
import importlib.util
import json
import sys
import traceback


def main(path):
    try:
        spec = importlib.util.spec_from_file_location("relapse_check", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.check()
        if result["control"] is not True:
            result = {"state": "cannot_test", "saw": "Normal use did not work, so the result means nothing."}
        elif result["state"] not in ("open", "closed"):
            result = {"state": "cannot_test", "saw": "The check gave no clear answer."}
    except Exception as error:
        frames = traceback.extract_tb(error.__traceback__)
        where = ""
        if frames:
            last = frames[-1]
            where = f" at {last.filename.rsplit('/', 1)[-1]}:{last.lineno}"
        result = {
            "state": "cannot_test",
            "saw": f"{type(error).__name__}: {error}{where}",
        }
    print(json.dumps({"state": result["state"], "saw": str(result["saw"])[:300]}))


if __name__ == "__main__":
    main(sys.argv[1])
