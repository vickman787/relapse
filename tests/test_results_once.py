import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class ResultsOnce(unittest.TestCase):
    def test_table_cleared_before_fill(self):
        html=(ROOT/"web"/"index.html").read_text()
        self.assertIn("tbody.innerHTML=''",html)
        # static table has 8 of 20 once; JS clears before adding
        self.assertEqual(html.count("<td>8 of 20</td>"),1)
if __name__=="__main__": unittest.main()
