import tempfile, unittest
from pathlib import Path
from relapse.agent import run_loop
class Agent(unittest.TestCase):
    def run_case(self,results):
        calls=[]
        def writer(n,last):
            calls.append(last); return f"# try {n}"
        def judge(source):
            return results.pop(0)
        with tempfile.TemporaryDirectory() as tmp:
            report=run_loop("pkg","GHSA-x",writer,judge,Path(tmp)/"out")
            files=sorted(p.name for p in (Path(tmp)/"out").iterdir())
        return report,calls,files
    def test_accepted_try1(self):
        r,_,f=self.run_case([{"accepted":True,"reasons":[]}])
        self.assertTrue(r["accepted"]); self.assertIn("try1.py",f)
    def test_accepted_try3(self):
        r,calls,_=self.run_case([{"accepted":False,"reasons":["closed on bad"]},
            {"accepted":False,"reasons":["normal use broke"]},
            {"accepted":True,"reasons":[]}])
        self.assertTrue(r["accepted"]); self.assertEqual(calls[1],"closed on bad")
    def test_rejected_3(self):
        r,_,_=self.run_case([{"accepted":False,"reasons":["no"]}]*3)
        self.assertFalse(r["accepted"]); self.assertEqual(len(r["tries"]),3)
    def test_runner_crash(self):
        def writer(n,last): return "# x"
        def judge(source): raise RuntimeError("docker down")
        with tempfile.TemporaryDirectory() as tmp:
            r=run_loop("pkg","GHSA-x",writer,judge,Path(tmp)/"out")
        self.assertIn("runner crash",r["tries"][0]["reasons"][0])
    def test_limit_reached(self):
        def writer(n,last): raise RuntimeError("spending limit reached")
        with tempfile.TemporaryDirectory() as tmp:
            r=run_loop("pkg","GHSA-x",writer,lambda s:{},Path(tmp)/"out")
        self.assertFalse(r["accepted"])
if __name__=="__main__": unittest.main()

class RightHoleLoop(unittest.TestCase):
    def test_wrong_hole_then_right(self):
        import tempfile
        from relapse.accept import accept_check
        from relapse.models import Pair, Reading
        pairs=[Pair("1.0","1.1")]
        def run(version):
            return Reading("open" if version=="1.0" else "closed",True,"saw")
        sources=iter(["def check(): pass  # wrong","def check(): pass  # right"])
        readings=iter([Reading("closed",True,"saw"),Reading("open",True,"saw")])
        def writer(n,last): return next(sources)
        def judge(source):
            return accept_check(source,pairs,run,lambda: next(readings),["GHSA-x"])
        with tempfile.TemporaryDirectory() as tmp:
            report=run_loop("pkg","GHSA-y",writer,judge,out_dir=tmp)
        self.assertEqual(len(report["tries"]),2)
        self.assertFalse(report["tries"][0]["accepted"])
        self.assertTrue(report["accepted"])
