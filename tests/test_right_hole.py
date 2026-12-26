import unittest
from types import SimpleNamespace
from relapse.right_hole import right_hole_verdict, WRONG
class RightHole(unittest.TestCase):
    def test_f9vj_wrong_hole_rejected(self):
        # f9vj check stayed closed with security.py fix removed
        reading=SimpleNamespace(state="closed",control=True)
        ok,note=right_hole_verdict(reading,["GHSA-q34m-jh98-gwm2"])
        self.assertFalse(ok); self.assertEqual(note,WRONG)
    def test_open_again_accepted(self):
        ok,_=right_hole_verdict(SimpleNamespace(state="open",control=True),[])
        self.assertTrue(ok)
    def test_unconfirmed_with_others(self):
        ok,note=right_hole_verdict(None,["GHSA-x"])
        self.assertFalse(ok); self.assertEqual(note,"right hole not confirmed")
    def test_only_hole(self):
        ok,note=right_hole_verdict(None,[])
        self.assertTrue(ok)
if __name__=="__main__": unittest.main()
