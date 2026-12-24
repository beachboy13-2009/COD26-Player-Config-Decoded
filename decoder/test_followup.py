import unittest
from identifiers import lookup, profile_id
from reference import classify

class NewFamilies(unittest.TestCase):
    def test_meat_shield(self):
        for suffix,ident in (("Gpad","12CD9E97"),("KBM","E8B99BBF")):
            for revision in ("0","1"):
                key = ident+"@"+revision
                self.assertEqual(lookup("g.cod26.1.0.b",1,key,"string")["name"],
                                 "MeatShieldInputType"+suffix)
                self.assertIsNone(lookup("g.cod26.1.0.b",1,key,"bool"))
                self.assertIsNone(lookup("g.cod26.pm.1.0.b",1,key,"string"))

    def test_collision(self):
        self.assertEqual(profile_id("Walkkeybindlayoutdefault"),profile_id("WallDiveBehaviorGpad"))
        for ident,suffix in (("51A0DC03","Gpad"),("69DB6A0B","KBM")):
            match=lookup("g.cod25.pm.1.0.b0",1,ident+"@0","string")
            self.assertEqual(match["name"],"WallDiveBehavior"+suffix)
            self.assertEqual(match["evidence"],"lexical")

    def test_boolean_family(self):
        self.assertEqual(profile_id("AutoFireAtObjectsBehavior"),"5FC3EC4F")
        for ident,suffix in (("EDE6DC3C",""),("341407A6","Gpad"),("54F4A708","KBM")):
            self.assertEqual(profile_id("AutoFireAtEnemyVehicles"+suffix),ident)
        for ident,suffix in (("D5E7CBAD","Gpad"),("31AE0BC5","KBM")):
            self.assertEqual(profile_id("AutoFireAtEnemyEquipment"+suffix),ident)

    def test_alias(self):
        row=dict(file="g.cod26.1.0.b",section=1,kind="f32",key="86F953E6@1")
        classify(row)
        self.assertEqual(row["name"],"AimResponseCurveAdjustAccelValue")
        self.assertEqual(row["ui_alias"],"AimResponseCurveSlopeScale")
        self.assertEqual(row["name_status"],"high")
        self.assertEqual(row["profile_options"][0]["ui_key"],"&#options/aim_response_curve_slope_scale")
