"""Gate 3 tests: AI caps and record, writer parsing, explainer shape."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relapse import ai
from relapse.explain import check_shape, explain, fixed_sentence
from relapse.models import Hole, Pair
from relapse.write import parse_reply


def fake_reply(text, tokens_in=1000, tokens_out=200):
    return {
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": tokens_in, "completion_tokens": tokens_out},
    }


class AiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.id().replace(".", "_"))
        self.patches = [
            mock.patch.object(ai, "_log_path", lambda: self.tmp / "ai_calls.jsonl"),
            mock.patch.object(
                ai, "_cache_path", lambda job, prompt, model: self.tmp / "cache.json"
            ),
        ]
        for patch in self.patches:
            patch.start()
        self.tmp.mkdir(exist_ok=True)

    def tearDown(self):
        for patch in self.patches:
            patch.stop()
        for path in self.tmp.glob("*"):
            path.unlink()
        self.tmp.rmdir()

    def test_default_is_fortytwo_only(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            cfg = ai.settings()
        self.assertIn("fortytwo.network", cfg["base_url"])
        self.assertEqual(cfg["max_spend"], 5)
        root = Path(__file__).resolve().parent.parent
        for path in root.rglob("*.py"):
            if "tests" in path.parts:
                continue
            self.assertNotIn("api.openai.com", path.read_text(), str(path))

    def test_call_is_recorded_without_keys(self):
        text = ai.call(
            "writer:test", "hello", transport=lambda cfg, body: fake_reply("hi")
        )
        self.assertEqual(text, "hi")
        calls = ai.past_calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["job"], "writer:test")
        self.assertEqual(calls[0]["tokens_in"], 1000)
        self.assertNotIn("key", json.dumps(calls[0]).lower().replace("tokens", ""))

    def test_saved_answer_is_reused_for_free(self):
        ai.call("writer:test", "hello", transport=lambda cfg, body: fake_reply("hi"))
        again = ai.call(
            "writer:test",
            "hello",
            transport=lambda cfg, body: self.fail("should not call again"),
        )
        self.assertEqual(again, "hi")
        self.assertEqual(len(ai.past_calls()), 1)

    def test_call_cap_stops(self):
        with mock.patch.dict(os.environ, {"AI_MAX_CALLS": "0"}):
            with self.assertRaises(ai.CapReached):
                ai.call("writer:test", "hello", transport=lambda c, b: fake_reply("x"))

    def test_spend_cap_stops(self):
        ai._record({"job": "writer:test", "cost_usd": 5.0})
        with self.assertRaises(ai.CapReached):
            ai.call("writer:test", "hello", transport=lambda c, b: fake_reply("x"))


class WriterParseTests(unittest.TestCase):
    def test_code_block(self):
        code, cannot = parse_reply("```python\ndef check():\n    return {}\n```")
        self.assertIn("def check", code)
        self.assertIsNone(cannot)

    def test_cannot_check(self):
        code, cannot = parse_reply('{"cannot_check": "needs a live server"}')
        self.assertIsNone(code)
        self.assertEqual(cannot, "needs a live server")

    def test_no_check_function(self):
        code, cannot = parse_reply("I cannot help with that.")
        self.assertIsNone(code)
        self.assertIn("no check", cannot)


class ExplainerTests(unittest.TestCase):
    def hole_pair(self):
        return Hole(id="GHSA-test", summary="dummy summary"), Pair("1.0", "1.1")

    def test_fixed_sentence_has_good_shape(self):
        data = fixed_sentence("jinja2", "GHSA-test", "1.0", "1.1")
        self.assertEqual(check_shape(data), [])

    def test_bad_shape_is_listed(self):
        problems = check_shape({"headline": "x", "way_in": []})
        self.assertTrue(problems)

    def test_good_ai_reply_is_used(self):
        hole, pair = self.hole_pair()
        good = json.dumps(
            {
                "headline": "A visitor could reach a protected page.",
                "what_could_happen": "A visitor could ask for a file outside the public folder and get it.",
                "way_in": [
                    {"title": "A visitor asks", "text": "They ask for a private file by name."},
                    {"title": "No check", "text": "Nothing stops the name leaving the folder."},
                    {"title": "Files go out", "text": "The private file could be sent back."},
                ],
            }
        )
        with mock.patch.object(ai, "call", return_value=good):
            data = explain("jinja2", hole, pair, ["saw dummy"])
        self.assertEqual(data["source"], "Explained by AI from the public record")

    def test_bad_ai_reply_falls_back(self):
        hole, pair = self.hole_pair()
        with mock.patch.object(ai, "call", return_value="not json"):
            data = explain("jinja2", hole, pair, ["saw dummy"])
        self.assertEqual(data["source"], "fixed sentence from saved facts")


if __name__ == "__main__":
    unittest.main()
