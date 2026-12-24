import json
import unittest

from identifiers import HERE, NAMES, OPTIONS, lookup, profile_id
from option_registry import BY_TOKEN, BY_ID
from reference import classify


class OptionTests(unittest.TestCase):
    def test_token_and_profile_domains(self):
        sources = json.loads((HERE / "sources.json").read_text())
        self.assertEqual(len(BY_TOKEN.keys() & OPTIONS.keys()), 151)
        self.assertEqual(sum(bool(BY_TOKEN[t].get("id")) for t in BY_TOKEN.keys() & OPTIONS.keys()), 126)
        self.assertGreaterEqual(len(BY_ID.keys() & NAMES.keys()), 529)
        for token, row in BY_TOKEN.items():
            self.assertIn(row["source"], sources)
            if "profile_option" in row:
                self.assertEqual(profile_id(row["profile_option"]), row["id"])
                self.assertIn(row, BY_ID[row["id"]])
        self.assertNotIn("F00628FC", NAMES)  # UI declaration alone does not create a schema.

    def test_collision_and_order_reset(self):
        self.assertEqual(profile_id("splashesdisplayresolutionsinactiverelatedprompts"), "4935CCFC")
        self.assertEqual(NAMES["4935CCFC"]["name"], "splashes_invert_feed_order_setting")
        self.assertEqual(BY_TOKEN["4DC9CABC1F913CE0"]["id"], "4935CCFC")
        self.assertEqual(NAMES["81BF08E1"]["name"], "br_codcaster_starting_camera")
        self.assertEqual(NAMES["1AFB5471"]["name"], "UseAnonymizationSelfLocal")
        self.assertNotIn("2AA5AB76", NAMES)

    def test_widget_type_does_not_override_storage(self):
        r = dict(file="g.cod26.1.0.b", section=1, key="E7067785@0", kind="string")
        classify(r)
        self.assertEqual(r["profile_options"][0]["widget"], "ToggleButton")
        self.assertEqual((r["name"], r["kind"], r["name_status"]), ("ActiveRollVignetting", "string", "high"))
        for file, sec, scope, kind in [("g.cod26.pm.1.0.b",1,0,"string"), (r["file"],1,1,"string"),
                                       (r["file"],1,0,"bool"), (r["file"],2,0,"string")]:
            self.assertIsNone(lookup(file,sec,f"E7067785@{scope}",kind))

    def test_october_captions_are_display_only(self):
        from option_registry import describe, ENGLISH
        self.assertEqual(len(ENGLISH), 734)
        self.assertEqual(sum("hash_" in key for key in ENGLISH), 190)
        rows = {o["caption"]: o for o in BY_ID["CCEFA249"]}
        shape = rows["Minimap Shape (Multiplayer/Zombie)"]
        self.assertEqual(shape["choice_captions"], ["Round", "Square"])
        self.assertIn("Minimap Shape", describe(shape))
        self.assertEqual(rows["Minimap Rotation"]["choice_captions"], ["Off", "On"])
        self.assertEqual(BY_ID["66E470C6"][0]["caption"], "Radar")
        for item in BY_TOKEN.values():
            if "choice_captions" in item:
                self.assertEqual(len(item["choice_captions"]), len(item["label_refs"]))
                self.assertEqual(item["source"], "registry_oct")
