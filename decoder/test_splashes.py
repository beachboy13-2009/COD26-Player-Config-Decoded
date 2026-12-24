import unittest

from identifiers import CATEGORIES, OPTIONS, option_id, option_name


class SplashNames(unittest.TestCase):
    def test_prefix_states(self):
        self.assertEqual(option_id("splashes_update_category_"), "357A8AA178720C50")
        self.assertEqual(option_id("splashes_callout_category_"), "6C7D5583EF583E9F")

    def test_legacy_categories(self):
        self.assertEqual(len(CATEGORIES), 18)
        for token, category in CATEGORIES.items():
            with self.subTest(token=token):
                suffix, group = category.rsplit("_", 1)
                if suffix == "down":
                    suffix = {"1BA710EE3789C6F4": "downs_wz",
                              "1BF20EEE37C9AF08": "downs_mp"}[token]
                name = f"splashes_{group}_category_{suffix}"
                self.assertEqual(option_id(name), token)
                self.assertEqual(OPTIONS[token]["option"], name)
                self.assertEqual(option_name(token), name)
        self.assertEqual(option_id("splashes_callout_category_body_shield"), "329C35B3CF8BEDC1")

    def test_profile_guards(self):
        from evidence import splash_profile
        row = dict(file="g.cod26.1.0.b", section=1, key="A32BBA64@0", kind="i32",
                   name="splashes_callout_downs_setting_mp", A=53673, B=7764)
        mp, wz = "1BF20EEE37C9AF08", "1BA710EE3789C6F4"
        self.assertEqual(splash_profile(mp, [row])["id"], "A32BBA64")
        self.assertIsNone(splash_profile(wz, [row]))
        for k, v in dict(file="g.cod26.pm.1.0.b", section=2, key="A32BBA64@1",
                         kind="bool", name=None, A=60079, B=0).items():
            self.assertIsNone(splash_profile(mp, [{**row, k: v}]))
        self.assertIsNone(splash_profile("0000000000000001", [row]))

    def test_pattern_exceptions(self):
        from identifiers import lookup, profile_id
        for key, name in (("823B40A3", "splashes_update_bounty_setting_dmz"),
                          ("9F69147A", "splashes_update_circle_movement_setting"),
                          ("94200DDF", "splashes_display_duration_setting"),
                          ("1666A016", "callout_splash_visibility_preset")):
            self.assertEqual(profile_id(name), key)
            for file in ("g.cod26.1.0.b", "g.cod25.1.0.b0", "g.cod25.1.0.b1"):
                self.assertEqual(lookup(file, 1, key+"@0", "i32")["name"], name)
                self.assertIsNone(lookup(file, 1, key+"@1", "i32"))

    def test_parent_menu_names(self):
        groups = (("achievement", "0971B29589C97387", "0918AC95897D407F"),
                  ("callout", "355311FF06083D8C", "350813FF05C85578"),
                  ("update_alert", "529DF77407268EDA", "5245E57406DBFA6E"))
        for group, mp, wz in groups:
            for mode, expected in (("mp", mp), ("wz", wz)):
                self.assertEqual(option_id(f"splashes_{group}_messaging_expander_{mode}"), expected)
        self.assertEqual(option_id("splashes_display_duration_slider"), "3E19921AFCE41094")

    def test_order_rejects_collision(self):
        from identifiers import profile_id, lookup
        proposal = "splashes_alert_category_alert_dropdown_wz"
        self.assertEqual(profile_id(proposal), "FC8711C1")
        self.assertFalse("displayconnectionmeter" < proposal.replace("_", "") < "displayhardwarealerticon")
        entry = lookup("g.cod26.1.0.b", 1, "FC8711C1@0", "i32")
        self.assertNotEqual((entry or {}).get("name"), proposal)
