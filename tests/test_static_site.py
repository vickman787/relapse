import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class StaticSite(unittest.TestCase):
    def test_html_readable_without_javascript(self):
        page=(ROOT/'web'/'index.html').read_text()
        self.assertIn('requests',page)
        self.assertIn('6 of 8',page)
        self.assertIn('>Closed<',page)
        self.assertNotIn('git clone https://github.com/vickman787/relapse',page)
if __name__=='__main__': unittest.main()
