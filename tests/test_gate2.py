"""Gate 2 tests: collector, judge and the section 6 table.

Run with: python -m unittest discover -s tests
Also works under pytest.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relapse.collect import is_affected, join_records, pick_pairs, fetch_osv_records
from relapse.judge import judge_check, scan_check, verdict
from relapse.models import Hole, Pair, Range, Reading

GOOD_CHECK = '''
def check():
    return {"control": True, "state": "closed", "saw": "dummy"}
'''


def hole(ranges, versions=None):
    return Hole(id="GHSA-test", ranges=ranges, versions=versions or [])


class TableTests(unittest.TestCase):
    """Every row of the table in section 6."""

    def test_still_closed(self):
        self.assertEqual(verdict(False, "closed")[0], "still_closed")

    def test_known_bad(self):
        self.assertEqual(verdict(True, "open")[0], "known_bad")

    def test_possible_comeback_is_private(self):
        meaning, show = verdict(False, "open")
        self.assertEqual(meaning, "possible_comeback")
        self.assertIn("private", show)

    def test_disagree(self):
        self.assertEqual(verdict(True, "closed")[0], "disagree")

    def test_cannot_test_is_not_tested(self):
        for affected in (True, False):
            self.assertEqual(verdict(affected, "cannot_test")[0], "no_answer")


class BranchTrapTests(unittest.TestCase):
    """Trap 1: urllib3 1.26.17 closed, then 2.0.5 open, is no comeback."""

    def setUp(self):
        self.hole = hole(
            [
                Range(introduced="0", fixed="1.26.17"),
                Range(introduced="2.0.0", fixed="2.0.6"),
            ]
        )

    def test_osv_says_who_is_affected(self):
        self.assertTrue(is_affected(self.hole, "1.26.16"))
        self.assertFalse(is_affected(self.hole, "1.26.17"))
        self.assertTrue(is_affected(self.hole, "2.0.5"))
        self.assertFalse(is_affected(self.hole, "2.0.6"))
        self.assertFalse(is_affected(self.hole, "2.5.0"))

    def test_2_0_5_open_is_known_bad_not_comeback(self):
        meaning, _ = verdict(is_affected(self.hole, "2.0.5"), "open")
        self.assertEqual(meaning, "known_bad")

    def test_pairs_are_per_branch(self):
        releases = {
            v: {"yanked": False, "wheel": True}
            for v in ("1.26.16", "1.26.17", "2.0.5", "2.0.6", "2.5.0")
        }
        pairs = pick_pairs(self.hole, releases)
        self.assertEqual(
            [(p.bad, p.fixed) for p in pairs],
            [("1.26.16", "1.26.17"), ("2.0.5", "2.0.6")],
        )


class JudgeTests(unittest.TestCase):
    def run_from(self, answers):
        def run(version):
            return answers[version]

        return run

    def test_good_check_accepted(self):
        run = self.run_from(
            {
                "1.0": Reading("open", True, "open"),
                "1.1": Reading("closed", True, "closed"),
            }
        )
        result = judge_check(GOOD_CHECK, [Pair("1.0", "1.1")], run)
        self.assertTrue(result["accepted"], result["reasons"])
        self.assertEqual(len(result["readings"]), 6)

    def test_always_closed_rejected(self):
        run = self.run_from(
            {
                "1.0": Reading("closed", True, "closed"),
                "1.1": Reading("closed", True, "closed"),
            }
        )
        result = judge_check(GOOD_CHECK, [Pair("1.0", "1.1")], run)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("wanted open" in r for r in result["reasons"]))

    def test_always_open_rejected(self):
        run = self.run_from(
            {
                "1.0": Reading("open", True, "open"),
                "1.1": Reading("open", True, "open"),
            }
        )
        result = judge_check(GOOD_CHECK, [Pair("1.0", "1.1")], run)
        self.assertFalse(result["accepted"])

    def test_control_failure_rejected(self):
        run = self.run_from(
            {
                "1.0": Reading("cannot_test", False, "normal use broke"),
                "1.1": Reading("closed", True, "closed"),
            }
        )
        result = judge_check(GOOD_CHECK, [Pair("1.0", "1.1")], run)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("normal use" in r for r in result["reasons"]))

    def test_flaky_check_rejected(self):
        answers = iter(
            [Reading("open", True), Reading("closed", True), Reading("open", True)]
            + [Reading("closed", True)] * 3
        )
        result = judge_check(GOOD_CHECK, [Pair("1.0", "1.1")], lambda v: next(answers))
        self.assertFalse(result["accepted"])
        self.assertTrue(any("different answers" in r for r in result["reasons"]))

    def test_every_installable_pair_must_pass(self):
        run = self.run_from(
            {
                "1.0": Reading("open", True),
                "1.1": Reading("closed", True),
                "2.0": Reading("closed", True),
                "2.1": Reading("closed", True),
            }
        )
        result = judge_check(
            GOOD_CHECK, [Pair("1.0", "1.1"), Pair("2.0", "2.1")], run
        )
        self.assertFalse(result["accepted"])

    def test_no_installable_pair_is_not_tested(self):
        pair = Pair("1.0", "1.1", bad_installable=False)
        result = judge_check(GOOD_CHECK, [pair], lambda v: Reading("open", True))
        self.assertFalse(result["accepted"])
        self.assertIn("not tested", result["reasons"][0])


class ScanTests(unittest.TestCase):
    def assertRejected(self, source, needle):
        reasons = scan_check(source)
        self.assertTrue(any(needle in r for r in reasons), reasons)

    def test_version_number_rejected(self):
        self.assertRejected(
            "import jinja2\ndef check():\n    return jinja2.__version__\n",
            "version number",
        )
        self.assertRejected(
            "from importlib.metadata import version\n",
            "metadata",
        )

    def test_banned_things_rejected(self):
        self.assertRejected("import subprocess\n", "subprocess")
        self.assertRejected("import ctypes\n", "ctypes")
        self.assertRejected("import multiprocessing\n", "multiprocessing")
        self.assertRejected("import os\nos.system('x')\n", "os.system")
        self.assertRejected("eval('1')\n", "eval")
        self.assertRejected("exec('1')\n", "exec")
        self.assertRejected("__import__('os')\n", "__import__")

    def test_hosts_and_paths_rejected(self):
        self.assertRejected("x = 'https://example.com/'\n", "not local")
        self.assertRejected("open('/etc/passwd')\n", "outside a temporary folder")
        self.assertEqual(scan_check("x = 'http://127.0.0.1:8000/'\n"), [])
        self.assertEqual(scan_check("open('/tmp/dummy.txt')\n"), [])
        self.assertEqual(scan_check("route = '/start'\n"), [])

    def test_long_check_rejected(self):
        self.assertRejected("\n".join(["x = 1"] * 81), "over 80 lines")

    def test_hand_checks_pass_the_scan(self):
        root = Path(__file__).resolve().parent.parent
        for path in sorted((root / "checks" / "hand").glob("*.py")):
            self.assertEqual(scan_check(path.read_text()), [], path.name)


class CollectorTests(unittest.TestCase):
    def test_pagination(self):
        pages = [
            {"vulns": [{"id": "A"}], "next_page_token": "t1"},
            {"next_page_token": "t2"},
            {"vulns": [{"id": "B"}]},
        ]
        seen = []

        def fetch(url, payload):
            seen.append(payload.get("page_token"))
            return pages[len(seen) - 1]

        records = fetch_osv_records("jinja2", fetch=fetch, sleep=lambda s: None)
        self.assertEqual([r["id"] for r in records], ["A", "B"])
        self.assertEqual(seen, [None, "t1", "t2"])

    def test_aliases_joined_and_withdrawn_skipped(self):
        records = [
            {
                "id": "GHSA-aaaa",
                "aliases": ["CVE-2024-1"],
                "summary": "hole",
                "affected": [
                    {
                        "package": {"name": "jinja2", "ecosystem": "PyPI"},
                        "ranges": [
                            {
                                "type": "ECOSYSTEM",
                                "events": [{"introduced": "0"}, {"fixed": "3.1.3"}],
                            }
                        ],
                    }
                ],
                "references": [
                    {"type": "WEB", "url": "https://github.com/x/y/commit/abc"}
                ],
            },
            {
                "id": "CVE-2024-1",
                "aliases": ["GHSA-aaaa"],
                "affected": [
                    {
                        "package": {"name": "jinja2", "ecosystem": "PyPI"},
                        "versions": ["3.1.2"],
                    }
                ],
            },
            {"id": "GHSA-gone", "withdrawn": "2024-01-01T00:00:00Z"},
        ]
        holes = join_records(records, "jinja2")
        self.assertEqual(len(holes), 1)
        self.assertEqual(holes[0].id, "GHSA-aaaa")
        self.assertEqual(holes[0].aliases, ["CVE-2024-1"])
        self.assertEqual(holes[0].versions, ["3.1.2"])
        self.assertEqual(len(holes[0].ranges), 1)
        self.assertEqual(holes[0].fix_links, ["https://github.com/x/y/commit/abc"])
        self.assertIsNone(holes[0].severity)

    def test_pick_pair_skips_prerelease_and_yanked(self):
        releases = {
            "1.0": {"yanked": False, "wheel": True},
            "1.1rc1": {"yanked": False, "wheel": True},
            "1.1": {"yanked": True, "wheel": False},
            "1.2": {"yanked": False, "wheel": True},
        }
        pairs = pick_pairs(hole([Range("0", "1.2")]), releases)
        self.assertEqual([(p.bad, p.fixed) for p in pairs], [("1.0", "1.2")])

    def test_versions_compared_as_versions_not_text(self):
        releases = {
            v: {"yanked": False, "wheel": True} for v in ("1.9", "1.10", "2.0")
        }
        pairs = pick_pairs(hole([Range("0", "2.0")]), releases)
        self.assertEqual(pairs[0].bad, "1.10")


if __name__ == "__main__":
    unittest.main()
