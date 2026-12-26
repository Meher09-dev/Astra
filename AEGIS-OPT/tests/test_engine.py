import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]/"backend"))
from engine import Sim, R

class T(unittest.TestCase):
    def test_stock_and_scores(self):
        v=Sim().view()
        for x in R: self.assertLessEqual(sum(a[x] for a in v["plan"]["allocation"].values()), sum(d["stock"][x] for d in v["depots"].values())+1)
        self.assertTrue(all(0<=p["score"]<=100 for p in v["priorities"].values()))
    def test_block_isolate_depot(self):
        s=Sim(); v=s.act({"type":"isolate","target":"G"})
        self.assertEqual(sum(v["plan"]["allocation"]["G"].values()),0)
        s.act({"type":"depot_down","target":"D1"})
    def test_override_rollback_whatif(self):
        s=Sim(); v=s.act({"type":"override","target":"A","resource":"food","value":100})
        self.assertAlmostEqual(v["plan"]["allocation"]["A"]["food"],100,0)
        self.assertEqual(s.act({"type":"rollback","value":1})["overrides"],{})
        s.whatif([{"type":"surge"}]); self.assertEqual(s.state["regions"]["A"]["demand"]["food"],300)
        with self.assertRaises(ValueError): s.act({"type":"override","target":"A","resource":"food","value":99999})
    def test_fleet(self):
        s=Sim(); s.act({"type":"dispatch","target":"TR-1"})
        for _ in range(12): s.act({"type":"tick"})
        self.assertEqual(next(u for u in s.state["units"] if u["id"]=="TR-1")["status"],"idle"); s.sitrep()

if __name__=="__main__": unittest.main()
