"""Explainer: plain words from saved facts only, checked by code."""
import json
import re
from pathlib import Path

from . import ai

ROOT = Path(__file__).resolve().parent.parent


def fixed_sentence(package, hole_id, bad, fixed):
    """Used when the AI text fails the shape check twice."""
    return {
        "headline": f"An old hole in {package} could open again.",
        "what_could_happen": (
            f"{hole_id} was fixed in {package} {fixed}. "
            f"Version {bad} did not have the protection."
        ),
        "way_in": [
            {"title": "A visitor asks", "text": "Someone uses the package in the way the old hole allowed."},
            {"title": "No check", "text": "The protection that was added in the fix is missing."},
            {"title": "It goes through", "text": "The thing the fix was meant to stop could happen."},
        ],
        "source": "fixed sentence from saved facts",
    }


def check_shape(data, severity=None):
    """Code checks the lengths and shape. Returns a list of problems."""
    problems = []
    if not isinstance(data, dict):
        return ["not a JSON object"]
    headline = data.get("headline")
    if not isinstance(headline, str) or not 10 <= len(headline) <= 90:
        problems.append("headline must be 10 to 90 characters")
    body = data.get("what_could_happen")
    if not isinstance(body, str) or not 20 <= len(body) <= 300:
        problems.append("what_could_happen must be 20 to 300 characters")
    steps = data.get("way_in")
    if not isinstance(steps, list) or len(steps) != 3:
        problems.append("way_in must have exactly 3 steps")
    else:
        for step in steps:
            if not isinstance(step, dict):
                problems.append("each step must be an object")
                break
            if not isinstance(step.get("title"), str) or not 3 <= len(step["title"]) <= 40:
                problems.append("step title must be 3 to 40 characters")
            if not isinstance(step.get("text"), str) or not 10 <= len(step["text"]) <= 200:
                problems.append("step text must be 10 to 200 characters")
    text = json.dumps(data)
    if "—" in text or "–" in text:
        problems.append("no long dashes")
    if re.search(r"\b(CVE|GHSA)-\S+", str(headline)):
        problems.append("headline must be plain words, not an ID")
    if str(headline).strip() == "Anyone could read private files.":
        problems.append("headline copied from the prompt example")
    vector = str(severity or "")
    no_confidentiality = "VC:N" in vector or "/C:N" in vector or vector.startswith("CVSS:3") and "C:N" in vector
    if no_confidentiality and re.search(
            r"\b(read|steal|leak|expose|private files|files go out)\b",
            text, re.I):
        problems.append("record shows no confidentiality impact")
    return problems


def explain(package, hole, pair, saw_lines, removed_lines=None, transport=None):
    """Ask the AI twice at most, then use the fixed sentence."""
    rules = (ROOT / "relapse" / "prompts" / "explainer.md").read_text()
    facts = [
        f"Package: {package}",
        f"Bad version: {pair.bad}. Fixed version: {pair.fixed}.",
        f"Summary: {hole.summary}",
        "Details: " + (getattr(hole, "details", "") or "")[:4000],
        "What the check saw: " + "; ".join(saw_lines),
    ]
    if removed_lines:
        facts.append("Lines that went missing:\n" + "\n".join(removed_lines[:10]))
    prompt = rules + "\n\nFacts:\n" + "\n".join(facts)

    for try_number in (1, 2, 3):
        reply = ai.call(
            f"explainer:{hole.id}",
            prompt,
            try_number=try_number,
            max_tokens=2000,
            transport=transport,
        )
        match = re.search(r"\{.*\}", reply, re.S)
        try:
            data = json.loads(match.group(0)) if match else None
        except json.JSONDecodeError:
            data = None
        if data is not None and not check_shape(data, getattr(hole, "severity", None)):
            data["source"] = "Explained by AI from the public record"
            return data
        problems = check_shape(data, getattr(hole, "severity", None)) if data else ["no JSON"]
        print("explainer rejected:", problems)
        prompt += "\n\nYour last reply failed this check: " + "; ".join(problems) + ". Return only the JSON, exactly as asked."
    return fixed_sentence(package, hole.id, pair.bad, pair.fixed)
