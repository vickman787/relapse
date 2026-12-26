import json, unittest
from pathlib import Path
from relapse.explain import check_shape
ROOT=Path(__file__).resolve().parent.parent
WRONG=["werkzeug-GHSA-29vq-49wr-vm6x","werkzeug-GHSA-g6x2-hccm-hh4m",
       "werkzeug-GHSA-87hc-h4r5-73f7","requests-GHSA-gc5v-m9x4-r6x2"]
class ExplainCheck(unittest.TestCase):
    def test_four_wrong_texts_rejected(self):
        for name in WRONG:
            data=json.loads((ROOT/"results"/"explain"/"rejected"/(name+".json")).read_text())
            problems=check_shape(data,"CVSS:4.0/VC:N")
            self.assertTrue(problems,name)
    def test_prompt_headline_rejected(self):
        data={"headline":"Anyone could read private files.",
              "what_could_happen":"Something could happen to a user of this package.",
              "way_in":[{"title":"One step","text":"A person does a thing here."}]*3}
        self.assertTrue(check_shape(data))
if __name__=="__main__": unittest.main()
