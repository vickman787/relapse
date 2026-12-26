"""Judge: plain code decides. AI can never mark a hole open or closed.

A check is trusted only if it says open on the bad version, closed on
the fixed version, normal use works on both, it gives the same answer
3 times in a row on both, it passes the code scan, and it passes on
every installable pair when a hole has several ranges.
"""
import ast
import re

MAX_LINES = 80

BANNED_IMPORTS = {"subprocess", "ctypes", "multiprocessing"}
BANNED_CALLS = {"eval", "exec", "__import__"}
BANNED_ATTRS = {"system", "popen", "getsource", "__version__", "version"}
HOST = re.compile(r"(?:https?://|www\.)([A-Za-z0-9.-]+)")
LOCAL_HOSTS = {"127.0.0.1", "localhost"}


def scan_check(source):
    """Read a check with ast and list every reason to reject it.

    The scan is an extra lock. The sealed container is the real one.
    """
    reasons = []
    if len(source.splitlines()) > MAX_LINES:
        reasons.append(f"check is over {MAX_LINES} lines")
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [f"check does not parse: {error.msg}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in BANNED_IMPORTS:
                    reasons.append(f"check imports {root}")
                if alias.name.startswith("importlib.metadata") or root == "pkg_resources":
                    reasons.append("check reads package metadata, not behaviour")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = module.split(".")[0]
            if root in BANNED_IMPORTS:
                reasons.append(f"check imports {root}")
            if module.startswith("importlib.metadata") or root == "pkg_resources":
                reasons.append("check reads package metadata, not behaviour")
            for alias in node.names:
                if alias.name in ("__version__", "version"):
                    reasons.append("check reads the version number, not behaviour")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in BANNED_CALLS:
                reasons.append(f"check calls {func.id}")
            if isinstance(func, ast.Attribute) and func.attr in ("system", "popen"):
                reasons.append(f"check calls os.{func.attr}")
            if isinstance(func, ast.Attribute) and func.attr == "getsource":
                reasons.append("check reads source text, not behaviour")
            # Paths: only where a file is opened, so a web route like
            # "/start" is not read as a file path.
            opens_file = (isinstance(func, ast.Name) and func.id in ("open", "Path")) or (
                isinstance(func, ast.Attribute) and func.attr in ("open", "Path")
            )
            if opens_file:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        path = arg.value
                        if path.startswith("/") and not path.startswith("/tmp"):
                            reasons.append(
                                "check uses a path outside a temporary "
                                f"folder: {path}"
                            )
        elif isinstance(node, ast.Attribute):
            if node.attr == "__version__":
                reasons.append("check reads the version number, not behaviour")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value
            for host in HOST.findall(text):
                if host not in LOCAL_HOSTS:
                    reasons.append(f"check names a host that is not local: {host}")
            if text.endswith(".py") and ("/" in text):
                reasons.append("check reads a source file, not behaviour")
    # One of each reason, in the order found.
    return list(dict.fromkeys(reasons))


def judge_check(source, pairs, run):
    """Decide whether a check can be trusted.

    ``run(version)`` runs the check once in the sealed container and
    returns a Reading. The judge never runs package code itself.
    Every rejected try is returned with its reason, to be saved.
    """
    reasons = scan_check(source)
    if reasons:
        return {"accepted": False, "reasons": reasons, "readings": []}
    installable = [pair for pair in pairs if pair.installable]
    if not installable:
        return {
            "accepted": False,
            "reasons": ["no pair can be installed, so the hole is not tested"],
            "readings": [],
        }

    readings = []
    for pair in installable:
        for version, wanted in ((pair.bad, "open"), (pair.fixed, "closed")):
            answers = []
            for _ in range(3):
                reading = run(version)
                answers.append(reading.state)
                readings.append(
                    {
                        "version": version,
                        "wanted": wanted,
                        "state": reading.state,
                        "control": reading.control,
                        "saw": reading.saw,
                    }
                )
                if not reading.control:
                    reasons.append(
                        f"normal use did not work on {version}, "
                        "so the result means nothing"
                    )
                    break
            if len(set(answers)) > 1:
                reasons.append(
                    f"check gave different answers on {version}: {answers}"
                )
            elif answers and answers[0] != wanted:
                reasons.append(
                    f"check said {answers[0]} on {version}, wanted {wanted}"
                )
    return {"accepted": not reasons, "reasons": reasons, "readings": readings}


def verdict(osv_affected, state):
    """Read one answer, using the table in section 6.

    Returns (meaning, show). A possible comeback stays private until
    the owner has seen it. A broken copy is "cannot test", never open.
    """
    if state == "cannot_test":
        return ("no_answer", "not tested")
    if not osv_affected and state == "closed":
        return ("still_closed", "violet brick")
    if osv_affected and state == "open":
        return ("known_bad", "Known bad version, update it")
    if not osv_affected and state == "open":
        return ("possible_comeback", "private, go to the owner first")
    if osv_affected and state == "closed":
        return ("disagree", "Needs a look")
    return ("no_answer", "not tested")
