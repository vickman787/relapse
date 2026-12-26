"""One meaning of accepted: judge passes AND right-hole test passes."""
from .judge import judge_check
from .right_hole import right_hole_verdict

def accept_check(source, pairs, run, right_hole_run=None, others=()):
    result = judge_check(source, pairs, run)
    if not result["accepted"]:
        result["state"] = "rejected"
        return result
    reading = right_hole_run() if right_hole_run else None
    ok, note = right_hole_verdict(reading, list(others))
    result["right_hole"] = note
    if ok:
        result["state"] = "accepted"
    elif note == "right hole not confirmed":
        result["accepted"] = False
        result["state"] = "right hole not confirmed"
        result["reasons"] = [note]
    else:
        result["accepted"] = False
        result["state"] = "rejected"
        result["reasons"] = [note]
    return result
