import json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class SearchData(unittest.TestCase):
    def test_every_results_package_has_a_wall(self):
        data=json.loads((ROOT/'web'/'data.json').read_text())
        packages={json.loads(f.read_text())['package']
                  for f in (ROOT/'results').glob('judge-*.json')}
        for package in packages:
            self.assertIn(package, data['walls'], package)
    def test_accepted_checks_show_closed(self):
        data=json.loads((ROOT/'web'/'data.json').read_text())
        for f in (ROOT/'results').glob('judge-*.json'):
            judged=json.loads(f.read_text())
            if not judged.get('accepted'): continue
            bricks=data['walls'][judged['package']]
            brick=next(b for b in bricks if b['hole']==judged['hole'])
            self.assertEqual(brick['state'],'closed',judged['hole'])
if __name__=='__main__': unittest.main()
