import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class SiteNumbers(unittest.TestCase):
    def test_right_hole_matches(self):
        rh=json.load(open(ROOT/"results"/"right_hole.json"))
        data=json.load(open(ROOT/"web"/"data.json"))
        self.assertEqual(data["right_hole"]["study_passed"],rh["study_passed"])
        html=(ROOT/"web"/"index.html").read_text()
        self.assertIn(f'{rh["study_passed"]} of {rh["study_total"]}',html)
if __name__=="__main__": unittest.main()
