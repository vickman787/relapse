import unittest
from relapse.action_check import verdict
class Verdict(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(verdict("closed","open"),
            (False,"This change opens an old hole again."))
        self.assertEqual(verdict("open","open"),
            (False,"This old hole is already open on main. This change did not cause it."))
        self.assertEqual(verdict("open","closed"),
            (True,"This change closes an old hole."))
        self.assertEqual(verdict("closed","closed"),
            (True,"Old holes are still closed."))
        for base in ("open","closed","cannot_test"):
            self.assertEqual(verdict(base,"cannot_test"),
                (False,"Not tested. We cannot say it is safe."))
if __name__=="__main__": unittest.main()
