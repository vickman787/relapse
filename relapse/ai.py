"""One small file for every AI call, so the provider can be swapped.

Defaults point at FortyTwo. There is no other provider default in
this project. Every call is recorded in results/ai_calls.jsonl with
job, model, tokens, time, try number and outcome. Keys are never
saved. Calls stop at AI_MAX_CALLS and AI_MAX_SPEND_USD.
"""
import hashlib
import json
import os
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE_URL = "https://api.fortytwo.network/v1"
DEFAULT_MODEL = "qwen/qwen4-35b-a3b"
# Careful price guess for the spend cap, in dollars per million
# tokens. Real FortyTwo prices for this model family were lower.
# The cap uses the guess, so it stops early, never late.
PRICE_IN = 1.00
PRICE_OUT = 4.00


class CapReached(Exception):
    pass


def _env(name, default=""):
    return os.environ.get(name, default).strip()


def settings():
    return {
        "base_url": _env("AI_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        "api_key": _env("AI_API_KEY"),
        "model": _env("AI_MODEL", DEFAULT_MODEL),
        "max_calls": int(_env("AI_MAX_CALLS", "80")),
        "max_spend": float(_env("AI_MAX_SPEND_USD", "5")),
    }


def _log_path():
    return ROOT / "results" / "ai_calls.jsonl"


def past_calls():
    path = _log_path()
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def spend_so_far(calls=None):
    calls = past_calls() if calls is None else calls
    return sum(call.get("cost_usd", 0) for call in calls)


def estimate_cost(tokens_in, tokens_out):
    return tokens_in / 1e6 * PRICE_IN + tokens_out / 1e6 * PRICE_OUT


def _record(entry):
    path = _log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(entry) + "\n")


def _cache_path(job, prompt, model):
    key = hashlib.sha256(f"{job}\0{model}\0{prompt}".encode()).hexdigest()
    return ROOT / "results" / "ai_cache" / f"{key}.json"


def call(job, prompt, try_number=1, max_tokens=1200, transport=None,
         reasoning="none", use_cache=True):
    """One AI call. Returns the reply text.

    Saved answers are reused when the input has not changed, and a
    reused answer costs nothing and is not counted as a new call.
    The tidy test turns the cache off, because each run must be fresh.
    """
    cfg = settings()
    cache = _cache_path(job, prompt, cfg["model"])
    if use_cache and cache.exists():
        return json.loads(cache.read_text())["text"]

    calls = past_calls()
    if len(calls) >= cfg["max_calls"]:
        raise CapReached(f"AI_MAX_CALLS reached ({cfg['max_calls']})")
    if spend_so_far(calls) >= cfg["max_spend"]:
        raise CapReached(f"AI_MAX_SPEND_USD reached (${cfg['max_spend']})")
    if not cfg["api_key"] and transport is None:
        raise CapReached("AI_API_KEY is not set. Put it in .env, never in chat.")

    body = {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.2,
        # FortyTwo models reason before answering, and that reasoning
        # counts against the output limit. At the default level, and
        # at low, the writer spent 4,000 tokens thinking and returned
        # no check (2026-12-26, in results/ai_calls.jsonl). None turns
        # reasoning off. The check is small, and the judge, not the
        # model, decides whether it is right. The writer asks for low
        # reasoning with a much larger output limit, because checks
        # written with no reasoning kept missing the hole.
        "reasoning_effort": reasoning,
    }
    started = time.monotonic()
    outcome = "ok"
    try:
        if transport is not None:
            reply = transport(cfg, body)
        else:
            request = urllib.request.Request(
                cfg["base_url"] + "/chat/completions",
                data=json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {cfg['api_key']}",
                },
            )
            with urllib.request.urlopen(request, timeout=180) as response:
                reply = json.loads(response.read().decode())
    except Exception as error:
        outcome = f"error: {type(error).__name__}"
        _record(
            {
                "job": job,
                "model": cfg["model"],
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0,
                "seconds": round(time.monotonic() - started, 3),
                "try": try_number,
                "outcome": outcome,
                "at": datetime.now(timezone.utc).isoformat(),
            }
        )
        raise

    text = reply["choices"][0]["message"]["content"]
    if not text:
        outcome = "error: empty reply, output limit reached while thinking"
    usage = reply.get("usage") or {}
    tokens_in = int(usage.get("prompt_tokens") or 0)
    tokens_out = int(usage.get("completion_tokens") or 0)
    _record(
        {
            "job": job,
            "model": cfg["model"],
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": round(estimate_cost(tokens_in, tokens_out), 6),
            "seconds": round(time.monotonic() - started, 3),
            "try": try_number,
            "outcome": outcome,
            "at": datetime.now(timezone.utc).isoformat(),
        }
    )
    cache.parent.mkdir(parents=True, exist_ok=True)
    if text and use_cache:
        cache.write_text(json.dumps({"text": text}) + "\n")
    return text or ""
