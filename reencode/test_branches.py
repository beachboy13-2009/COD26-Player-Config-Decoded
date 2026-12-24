"""Presentation hints do not alter identifiers, sharing or writer permissions."""
import os
import unittest
from pathlib import Path

import menu_editor as editor
import branches
import stage
from menu_paths import PAGES
from test_stage import example


class Placement(unittest.TestCase):
    def test_no_unidentified_placements(self):
        model = editor.model(example())
        self.assertFalse(model["extras"])
        self.assertEqual(branches.branch("LastDLogRecordOnFirstMatch"), None)
        self.assertEqual(branches.branch("MatchEndShouldRecordDLogInt"), None)
        self.assertEqual(branches.branch("ConfigCloudStorageEnabled"), None)
        self.assertEqual(branches.branch("PlaylistID"), None)
        self.assertEqual(branches.branch("Codcaster_team_allies_name"), None)

    def test_anchors_and_presentation(self):
        for lo, hi, anchor, _ in branches.REGISTRY:
            self.assertLessEqual(lo, hi)
            page = PAGES["S%03d" % anchor][0]
            for i in range(lo, hi+1):
                if "O%03d" % i in PAGES:
                    self.assertEqual(PAGES["O%03d" % i][0]["tab"],page["tab"])
        for anchor, _ in branches.NAMES.values():
            self.assertIn("S%03d" % anchor,PAGES)
        self.assertEqual(branches.title("AimAssistFOVScale"),"Aim Assist FOV Scaling")
        self.assertEqual(branches.title("ColorCustomizationSquad2AdvancedColor"),"Squad 2")
        self.assertEqual(branches.title("Freecam_default_fov"),"Free Camera Field of View")

    def test_mw4_labels_and_standard_rows(self):
        for rid in branches.MW4:
            self.assertIn(rid, PAGES)
        for rid in branches.STANDARD:
            self.assertTrue(rid.startswith("O") and rid in PAGES)
            self.assertTrue(any(lo <= int(rid[1:]) <= hi for lo, hi, _, _ in branches.REGISTRY))
        labels = {p["rid"]: p["label"] for p in editor.model(example())["pages"]}
        for rid, label in branches.MW4.items():
            self.assertEqual(labels[rid], label)
        self.assertEqual(PAGES["S189"][0]["label"], "Sprint Cancels Reload")

    @unittest.skipUnless(os.environ.get("COD26_PACK"), "requires private archive")
    def test_portable_boundary_and_hidden_coverage(self):
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        state = editor.model(data)
        regular = {s for p in state["pages"] if p["rid"].startswith("S") and
                   p["evidence"] not in ("none","candidate","shared") for s in p["ids"]}
        extras = [s for p in state["extras"] for s in p["ids"]]
        self.assertEqual(len(extras),len(set(extras)))
        self.assertFalse(set(extras) & regular)
        self.assertGreaterEqual(len(extras),673)
        linked = regular | set(extras)
        standard = {s for p in state["extras"] if p["standard"] for s in p["ids"]}
        for sid,c in state["controls"].items():
            if c["access"] != "READ ONLY" or "trial" in c:
                self.assertIn(sid,linked)
            if c["confidence"] == "unidentified":
                self.assertNotIn(sid,linked)
            if "portable" in c:
                self.assertIn(sid,regular | standard)
        for p in state["extras"]:
            anchor = PAGES[p["after"]][0]
            self.assertEqual((p["tab"],p["subtab"]),(anchor["tab"],anchor["subtab"]))
            self.assertTrue(p["label"])
            if p["label"] == "Free Camera Field of View":
                self.assertEqual((p["tab"],p["subtab"]),("Graphics","View"))
            self.assertEqual(p["standard"], p["rid"] in branches.STANDARD)
        self.assertEqual({p["rid"] for p in state["extras"] if p["standard"]}, set(branches.STANDARD))
        for p in state["pages"]:
            if p["rid"].startswith("O"):
                self.assertTrue(set(p["ids"]) <= linked)
