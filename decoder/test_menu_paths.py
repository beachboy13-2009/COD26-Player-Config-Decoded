import unittest

from menu_paths import PAGES, INDEX, annotate


class MenuPaths(unittest.TestCase):
    def test_six_part_match_and_aliases(self):
        self.assertEqual((len(PAGES), len(INDEX)), (587, 595))
        target, = PAGES["S004"][1]
        fields = ("file", "section", "key", "kind", "A", "B")
        row = dict(zip(fields, target))
        for field in fields:
            bad = dict(row, **{field: None})
            annotate(bad)
            self.assertNotIn("menu_locations", bad)
        annotate(row)
        self.assertEqual({r["tab"] for r in row["menu_locations"]}, {"Quick Settings", "Controller"})
        self.assertNotIn("name_status", row)

    def test_placements(self):
        self.assertNotIn("S064", PAGES)
        self.assertEqual([k[2] for k in PAGES["S096"][1]], ["3C6BFC3A@1"])
        self.assertEqual(PAGES["S316"][1][0][2], "F9E81DF9@0")
        self.assertEqual(PAGES["R316"][1][0][2], "66E470C6@1")
        self.assertEqual(PAGES["M316"][1], PAGES["S317"][1])
        self.assertEqual(PAGES["M316"][0]["evidence"], "shared")
        self.assertEqual(PAGES["S082"][0]["evidence"], "candidate")
        self.assertEqual(len(PAGES["S082"][1]), 2)
        for rid in ("S210", "S233", "S239"):
            self.assertEqual(PAGES[rid][0]["evidence"], "inferred")
        self.assertEqual({k[2:4] for k in PAGES["S211"][1]},
                         {("SustainabilityPauseRendering@0", "bool"),
                          ("SustainabilityPauseRendering@1", "i32")})
        self.assertEqual({k[3] for k in PAGES["S196"][1]}, {"i32", "string"})
        self.assertEqual(len(PAGES["S178"][1]), 8)
