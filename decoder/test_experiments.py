from itertools import combinations
import unittest
from experiments import plan, details
from read_player import MAIN, EXTRA, snapshot
from test_reader import frame,rec


class Experiments(unittest.TestCase):
    def test_design(self):
        codes=plan(["control "+str(i) for i in range(20)])
        self.assertEqual(len(codes),20)
        self.assertEqual(set(map(len,codes.values())),{6})
        self.assertTrue(all(v.count("1")==3 for v in codes.values()))
        self.assertTrue(all(sum(a!=b for a,b in zip(x,y))>=2 for x,y in combinations(codes.values(),2)))
        with self.assertRaises(ValueError):
            plan(["a","a"])

    def test_packed(self):
        rs=[snapshot({MAIN:frame(rec(1,1,11,bytes([v])+bytes(7)))},"Input") for v in [0,0,1,2,3,0]]
        out=details({"A":"101","B":"011"},rs)
        bits=[x for x in out["subfields"] if x["unit"].startswith("bit")]
        self.assertEqual([x["candidate"] for x in bits],["A","B"])
        self.assertEqual(out["other_changes"][0]["pattern"],"more_than_two_states")

    def test_reorder(self):
        def capture(a,b):
            t={str(j):dict(kind="u64 token",raw_le=str(v),value=f"0x{v:016X}",offset=j)
               for j,v in enumerate((a,b))}
            return {EXTRA[0]:(t,0)}
        a,b=capture(9,5),capture(5,9)
        out=details({"A":"1"},[a,a,b,a])
        self.assertEqual(len(out["reorders"]),1)
        self.assertEqual(out["subfields"],[])
