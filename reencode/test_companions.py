"""Companion flags travel with an imported setting. Synthetic stores only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import live
import stage
import menu_editor as editor
import presets
import specifics
from test_live import ACCOUNT, Base, plant
from test_specifics import Importing
from test_stage import example, frame, item

MAIN = stage.PROFILES[0]
TARGET, ADS = MAIN + "/1/21CD51FF@1/bool", MAIN + "/1/68F63ADB@1/bool"
FLAG, MOBILE = MAIN + "/1/E2482BDC@0/bool", MAIN + "/1/E3A0186B@0/bool"
ROLL = MAIN + "/1/10CF77F5@0/string"


def config(target=True, ads=True, changed=False, mobile=False, roll=None):
    data = example()
    first = item(0x10CF77F5, 9, roll.encode() + b"\0", 54236, 7764, scope=0) if roll else b""
    data[MAIN] = frame(first, item(0x21CD51FF, 1, bytes([target]), 17649, 20945),
                       item(0x68F63ADB, 1, bytes([ads]), 17649, 20945),
                       item(0xE2482BDC, 1, bytes([changed]), 57752, 48403, scope=0),
                       item(0xE3A0186B, 1, bytes([mobile]), 57752, 48403, scope=0)) + frame() + frame()
    return data


def preview(mine, theirs, **values):
    model, rows, other = editor.model(mine), editor.records(mine), editor.records(theirs)
    incoming = presets.recorded(editor.model(theirs), other)
    if values:
        slots = {model["controls"][sid]["portable"]["slot"]: sid for sid in values}
        incoming = {slot: values[sid] for slot, sid in slots.items()}
    return presets.preview(model, rows, incoming, theirs=other)


class Pairing(unittest.TestCase):
    def test_paired_settings_are_editable_menu_settings(self):
        labels = {r["label"] for r in stage.RULES.values()}
        self.assertTrue(all(s in labels for settings in specifics.PAIRED.values() for s in settings))
        model = editor.model(config())
        self.assertTrue(all(model["controls"][s].get("portable") and model["controls"][s]["access"] == "EDIT"
                            for s in (TARGET, ADS)))
        self.assertEqual(model["controls"][FLAG]["access"], "READ ONLY")

    def test_preview_carries_the_flag_of_a_changed_setting(self):
        result = preview(config(), config(target=False, changed=True, mobile=True))
        self.assertEqual(result["companions"], {TARGET: {FLAG: "true"}})
        self.assertEqual((result["values"][TARGET], result["values"][ADS]), ("false", "true"))
        # Unchanged settings, equal flags, unpaired flags and imports without records carry nothing.
        self.assertNotIn("companions", preview(config(), config(changed=True)))
        self.assertNotIn("companions", preview(config(), config(target=False)))
        self.assertNotIn("companions", preview(config(), config(target=False, mobile=True)))
        model, rows = editor.model(config()), editor.records(config())
        other = config(target=False, changed=True)
        bare = presets.preview(model, rows, presets.recorded(editor.model(other), editor.records(other)))
        self.assertNotIn("companions", bare)

    def test_copy_only_values_before_the_setting_keep_its_flag(self):
        mine, theirs = config(roll="off"), config(target=False, changed=True, roll="on")
        model = editor.model(mine)
        self.assertEqual(model["controls"][ROLL]["access"], "COPY ONLY")
        incoming = presets.recorded(editor.model(theirs), editor.records(theirs))
        slots = list(incoming)
        roll, target = (slots.index(model["controls"][s]["portable"]["slot"]) for s in (ROLL, TARGET))
        self.assertLess(roll, target)
        result = presets.preview(model, editor.records(mine), incoming, theirs=editor.records(theirs))
        self.assertEqual(result["companions"], {TARGET: {FLAG: "true"}})
        self.assertIn(ROLL, result["choices"])


class Restore(unittest.TestCase):
    start, restore = Importing.start, Importing.restore

    def test_import_preview_carries_the_flag(self):
        self.start(config())
        result = self.restore(config(target=False, changed=True, mobile=True))
        self.assertEqual(result["companions"], {TARGET: {FLAG: "true"}})
        # The unpaired mobile preset flag is still left alone and counted; the carried flag is not.
        self.assertEqual(result["other"], 1)


class Writing(unittest.TestCase):
    def test_flag_is_written_and_verified_with_its_setting(self):
        src = config()
        request = dict(edits={TARGET: "false"}, copies=[], companions={FLAG: "true"})
        out, report = editor.assemble(src, None, request)
        after = editor.records(out)
        self.assertEqual([stage.display(after[s]) for s in (TARGET, FLAG, MOBILE)], ["false", "true", "false"])
        self.assertEqual({c["id"] for c in report["changes"]}, {TARGET, FLAG})
        self.assertEqual(report["steps"]["companions"][0]["name"], "HasPlayerChangedAimAssistSetting")
        with TemporaryDirectory() as root:
            trial = editor.build(src, None, request, root)
            editor.verify(src, None, Path(root) / trial["trial"])

    def test_hand_edits_leave_the_flag(self):
        out, report = editor.assemble(config(), None, dict(edits={ADS: "false"}, copies=[]))
        self.assertEqual(stage.display(editor.records(out)[FLAG]), "false")
        self.assertEqual({c["id"] for c in report["changes"]}, {ADS})

    def test_rejects_unpaired_or_unchanged_flags(self):
        src = config()
        bad = [dict(edits={}, copies=[], companions={FLAG: "true"}),
               dict(edits={TARGET: "false"}, copies=[], companions={MOBILE: "true"}),
               dict(edits={TARGET: "false"}, copies=[], companions={FLAG: "false"}),
               dict(edits={TARGET: "false"}, copies=[], companions={FLAG: "1"}),
               dict(edits={TARGET: "false"}, copies=[], companions={TARGET: "true"}),
               dict(edits={TARGET: "false"}, copies=[], companions={}),
               dict(edits={TARGET: "false"}, copies=[], companions={MAIN + "/1/00000000@0/bool": "true"})]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                editor.assemble(src, None, request)
        volume = stage.TEXTS[-1] + "/0/Volume@0/f32"
        with self.assertRaisesRegex(ValueError, "Unsupported companion flag"):
            editor.assemble(src, None, dict(edits={volume: "0.25"}, copies=[], companions={FLAG: "true"}))


class Live(Base):
    def test_verify_and_swap_count_the_flag(self):
        self.live = plant(self.tmp / "pair" / "players", stores=config())
        app = self.ready()
        result = app.build(dict(edits={TARGET: "false"}, copies=[], companions={FLAG: "true"}))
        view = self.wait(app, app.verify(result["trial"]))
        self.assertTrue(view["result"]["ok"], view["result"])
        view = self.wait(app, app.swap(result["trial"]))
        self.assertEqual(view["status"], "done", view["error"])
        self.assertIn(" - 2 changes (", Path(view["result"]["archive"]).name)
        self.assertEqual(stage.display(editor.records(live.read_stores(self.live, ACCOUNT))[FLAG]), "true")


if __name__ == "__main__":
    unittest.main()
