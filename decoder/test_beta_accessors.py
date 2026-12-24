"""Only the two observed main stores can use the four beta accessor spellings."""
import json
import unittest

from identifiers import HERE, lookup, profile_id
from reference import classify


class BetaAccessors(unittest.TestCase):
    def test_spellings_and_schemas(self):
        sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
        for key, name, kind, line in [
            ("20945217@0", "seenTpmAttestationPopupVersion", "i32", 83),
            ("361FE50C@1", "loadingScreen_is_hint_overlay_hidden", "bool", 68),
            ("4AD58BD8@0", "seenWelcomeBetaScreen", "bool", 8),
            ("9222ED32@0", "hasEnrolledInAimAssistExperiment", "bool", 198),
        ]:
            with self.subTest(key=key):
                self.assertEqual(profile_id(name), key[:8])
                for file in ("g.cod25.1.0.b0", "g.cod25.1.0.b1", "g.cod26.1.0.b"):
                    row = dict(file=file, section=1, key=key, kind=kind)
                    classify(row)
                    self.assertEqual((row["name"], row["name_status"]), (name, "high"))
                    self.assertTrue(sources[row["evidence"]].endswith(f"#L{line}"))
                    self.assertIsNone(lookup(file, 2, key, kind))
                    self.assertIsNone(lookup(file, 1, key[:-1] + str(1-int(key[-1])), kind))
                    self.assertIsNone(lookup(file, 1, key, "i32" if kind == "bool" else "bool"))
                for file in ("g.cod26.pm.1.0.b", "g.cod26.1.0.l.b", "g.cod25.pm.1.0.b0"):
                    self.assertIsNone(lookup(file, 1, key, kind))

    def test_cross_title_extension(self):
        for key, name in [
            ("6814F3DD@0", "haseverseenagewarningpopup"),
            ("8AD3AEBF@1", "loadingScreen_is_showing_stat"),
            ("45D49299@1", "canAutoToggleGasMaskKBM"),
            ("D5A709D6@0", "canAutoToggleGasMaskGamepad"),
        ]:
            for file in ("g.cod25.1.0.b0", "g.cod25.1.0.b1", "g.cod26.1.0.b"):
                item = lookup(file, 1, key, "bool")
                self.assertEqual(item["name"], name)
                self.assertEqual(item["evidence"].startswith("inferred_device_pair"), key == "D5A709D6@0")
                self.assertIsNone(lookup(file, 1, key, "string"))
                self.assertIsNone(lookup(file, 1, key[:-1] + str(1-int(key[-1])), "bool"))
                self.assertIsNone(lookup(file, 2, key, "bool"))
            self.assertIsNone(lookup("g.cod26.pm.1.0.b", 1, key, "bool"))
        self.assertEqual(profile_id("canAutoToggleGasMask"), "B29BD4A3")
        self.assertNotEqual(profile_id("canAutoToggleGasMaskGpad"), "D5A709D6")

    def test_loading_screen_inference(self):
        sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
        label = "loadingScreen_is_showing_seasonal_milestones"
        self.assertEqual(profile_id(label), "62DA0D11")
        self.assertNotEqual(profile_id(label[:-1]), "62DA0D11")
        self.assertTrue(sources["sat_seasonal"].endswith("#L285"))
        self.assertTrue(sources["bo7_seasonal"].endswith("#L210"))
        for file in ("g.cod25.1.0.b0", "g.cod25.1.0.b1", "g.cod26.1.0.b"):
            row = dict(file=file, section=1, key="62DA0D11@1", kind="bool")
            classify(row)
            self.assertEqual((row["name"], row["name_status"]), (label, "high"))
            self.assertTrue(row["evidence"].startswith("inferred_loading_state,"))
            self.assertNotIn("ui_alias", row)
            self.assertIsNone(lookup(file, 2, "62DA0D11@1", "bool"))
            self.assertIsNone(lookup(file, 1, "62DA0D11@0", "bool"))
            self.assertIsNone(lookup(file, 1, "62DA0D11@1", "i32"))
        for file in ("g.cod26.pm.1.0.b", "g.cod26.1.0.l.b", "g.cod25.pm.1.0.b0"):
            self.assertIsNone(lookup(file, 1, "62DA0D11@1", "bool"))
