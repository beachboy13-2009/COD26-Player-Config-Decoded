"""MW4 standard menu wiring. Only synthetic data is embedded. Set COD26_PACK for the archive check."""
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import branches
import live
import stage
import catalog
import menu_editor as editor
import presets
import specifics
import standard
from menu_paths import PAGES
from test_stage import example, frame, item

MAIN, LOCAL, SYSTEM = stage.PROFILES[0], "g.cod26.1.0.l.txt", "s.1.0.cod26.txt"
DISPLAY = Path(__file__).with_name("menu") / "display.js"


def stores(audio=b"headphones_rex", hint=b""):
    data = example()
    sprint = item(0x00DA37A6, 9, b"sprint\0", 29490, 7764)
    data[MAIN] = frame(sprint) + frame() + frame()
    data[LOCAL] += b"AudioMixPreset@0;5555;35888 = " + audio + hint + b"\r\n"
    return data


def find(sheet, key):
    return next(e for e in sheet["controls"] if e["key"] == key)


class Rules(unittest.TestCase):
    def test_protected_records_stay_read_only_and_off_menu_rows_keep_their_rules(self):
        # Not being in the MW4 menu changes placement only: Arachnophobia (O265), Ledge Climb (O033) and
        # Hit Marker Sound Effects (S301) keep their rules.
        self.assertEqual(standard.PAGES["S214"][0]["evidence"], "candidate")
        self.assertIn(PAGES["O265"][1][0][:4], stage.RULES)
        self.assertLessEqual({PAGES["O033"][1][0][:4], PAGES["S301"][1][0][:4]}, stage.DONOR_RULES.keys())
        for rid in ("S360", "S361"):
            self.assertEqual(standard.PAGES[rid][1], PAGES[rid][1])
        labels = [r["label"] for r in [*stage.RULES.values(), *stage.DONOR_RULES.values()]]
        self.assertFalse([s for s in labels if "DedicatedMeleeSlotBehavior" in s])
        self.assertFalse([r for r in stage.RULES.values() if "hold_melee" in r["domain"]])
        # Device names stay in game. Only the fixed voice input mode is editable.
        self.assertEqual({k[2] for k in stage.RULES if "Device" in k[2]}, {"VoiceInputDevice@0"})

    def test_observed_lists(self):
        observed = {k[2]: r["domain"] for k, r in stage.RULES.items() if r["basis"] == "observed"}
        self.assertEqual(observed["AudioMixPreset@0"], "one of , headphones_rex")
        self.assertEqual(catalog.choices(observed["DC6C20E0@1"]),
                         ["thumbstick_default", "thumbstick_southpaw", "thumbstick_legacy",
                          "thumbstick_legacysouthpaw", "thumbstick_southpaw_ns", "thumbstick_legacysouthpaw_ns"])
        self.assertFalse([d for d in observed.values() if "_cer" in d])
        self.assertEqual(observed["811E5D7A@0"], "one of double_tap, hold")
        self.assertEqual(observed["63AD4E8C@1"], "0 to 1")

    def test_catalog_rejects_unproven_lists(self):
        roll, grenade, dot = ((MAIN, 1, "811E5D7A@0", "string"), (MAIN, 1, "63AD4E8C@1", "i32"),
                              (MAIN, 1, "1FD451DB@0", "bool"))
        bad = [(roll, dict(domain="one of double_tap, hold, hold_melee")), (roll, dict(domain="one of a, b, c, d")),
               (roll, dict(domain="one of hold")), (roll, dict(domain="one of Hold, Tap")), (roll, dict(tokens="")),
               (grenade, dict(domain="0 to 2")), (dot, dict(domain="0 to 1")), (roll, dict(basis="trial"))]
        for key, change in bad:
            catalog.validate_binary(key, stage.RULES[key])
            with self.subTest(key=key, change=change), self.assertRaises(ValueError):
                catalog.validate_binary(key, dict(stage.RULES[key], **change))
        audio = (LOCAL, 0, "AudioMixPreset@0", "text")
        catalog.validate_text(audio, stage.RULES[audio])
        for domain in ("one of , Headphones", "one of only", "default only", "one of , headphones_rex, "):
            with self.subTest(domain=domain), self.assertRaises(ValueError):
                catalog.validate_text(audio, dict(stage.RULES[audio], domain=domain))

    def test_extension_keeps_protected_controls_out(self):
        head = (Path(catalog.HERE) / "expanded.tsv").read_text(encoding="utf-8").splitlines()[0]
        rows = ["g.cod26.1.0.l.txt\t0\tConfigCloudStorageEnabled@0\ttext\t57752\t20945\t"
                "ConfigCloudStorageEnabled\tobserved\tone of a, b\t",
                "g.cod26.1.0.b\t1\t811E5D7A@0\tstring\t37467\t7764\tActiveRollBehaviorKBM\tobserved\t"
                "one of double_tap, hold_melee\t360E0AE11913C6E5"]
        with tempfile.TemporaryDirectory() as folder:
            for row in rows:
                path = Path(folder) / "expanded.tsv"
                path.write_text(head + "\n" + row + "\n", encoding="utf-8")
                with self.subTest(row=row[:40]), self.assertRaisesRegex(ValueError, "protected"):
                    catalog.load_extra({}, path)


class Writer(unittest.TestCase):
    def test_observed_binary_token_and_reverse_verify(self):
        src = stores()
        plan = stage.inspect(src)
        entry = find(plan, "00DA37A6@1")
        self.assertEqual((entry["basis"], entry["current"]), ("observed", "sprint"))
        entry["new"] = "super_sprint"
        out, report = stage.stage(src, plan)
        self.assertEqual(find(stage.inspect(out), "00DA37A6@1")["current"], "super_sprint")
        self.assertEqual(len(report["changes"]), 1)
        for value in ("tactical_sprint", "hold_melee", "Sprint", True):
            entry["new"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                stage.stage(src, plan)

    def test_audio_mix_blank_default(self):
        src = stores()
        plan = stage.inspect(src)
        entry = find(plan, "AudioMixPreset@0")
        self.assertEqual((entry["kind"], entry["current"]), ("text", "headphones_rex"))
        entry["new"] = ""
        out, _ = stage.stage(src, plan)
        self.assertEqual(out[LOCAL], src[LOCAL].replace(b"= headphones_rex", b"= "))
        self.assertEqual(find(stage.inspect(out), "AudioMixPreset@0")["current"], "")
        back = stage.inspect(out)
        find(back, "AudioMixPreset@0")["new"] = "headphones_rex"
        self.assertEqual(stage.stage(out, back)[0], src)
        entry["new"] = "headphones_cer"
        with self.assertRaises(ValueError):
            stage.stage(src, plan)
        commented = stores(hint=b" // one of x, y")
        self.assertFalse([e for e in stage.inspect(commented)["controls"] if e["key"] == "AudioMixPreset@0"])


class Pages(unittest.TestCase):
    def test_roles_links_and_labels(self):
        self.assertFalse(standard.ROLE.keys() & standard.PENDING.keys())
        for rid in [*standard.ROLE, *standard.PENDING, *standard.LINKS]:
            self.assertIn(rid, PAGES)
        roles = set(re.findall(r"^\s+(\w+):\[\"", DISPLAY.read_text(encoding="utf-8"), re.M))
        self.assertLessEqual(set(standard.ROLE.values()) | {"pending"}, roles)
        state = editor.model(stores())
        pages = {p["rid"]: p for p in state["pages"]}
        self.assertEqual(pages["S317"]["label"], "Minimap Rotation")
        self.assertEqual((pages["S360"]["evidence"], pages["S360"]["role"]), ("candidate", "offmenu"))
        self.assertEqual(pages["S264"]["ids"], [LOCAL + "/0/AudioMixPreset@0/text"])
        self.assertEqual(pages["S252"]["role"], "pending")
        self.assertEqual([pages[r]["variants"] for r in ("S215", "S315", "S317")], [3, 2, 1])


class Import(unittest.TestCase):
    def test_relinks_only_add_slots(self):
        with mock.patch.object(presets, "PAGES", PAGES):
            decoded = presets.catalog()
        self.assertEqual({k: v for k, v in presets.SLOTS.items() if k in decoded}, decoded)
        added = {k[2] for k in presets.SLOTS.keys() - decoded.keys()}
        self.assertLessEqual({"Brightness@0", "HDRGamma@0", "DxrDenoiser@0", "CCEFA249@1"}, added)
        with mock.patch.object(branches, "STANDARD", frozenset()):
            pages = presets.catalog()
        self.assertEqual({k: v for k, v in presets.SLOTS.items() if k in pages}, pages)

    def test_every_standard_setting_has_an_import_slot(self):
        offmenu = set(standard.ROLES["offmenu"].split())
        missing = []
        for rid, (page, links) in standard.PAGES.items():
            shown = rid in branches.STANDARD or rid.startswith("S") and rid not in offmenu
            if shown and page["evidence"] not in presets.BLOCKED:
                missing += [(rid, link[2]) for link in links if link not in presets.SLOTS
                            and (link[:4] in stage.RULES or link[:4] in stage.DONOR_RULES)]
        self.assertEqual(missing, [])
        self.assertIn("O090", {s["slot"][:4] for s in presets.SLOTS.values()})

    def test_scopes_apply_to_new_slots(self):
        data = stores()
        data[SYSTEM] += (b"DxrDenoiser@0;6377;7764 = Default // one of Default, FSR Ray Regeneration, "
                         b"DLSS Ray Reconstruction\r\n")
        state, rows = editor.model(data), editor.records(data)
        slot = {c["key"]: c["portable"]["slot"] for c in state["controls"].values() if c.get("portable")}
        self.assertIn("AudioMixPreset@0", slot)
        result = presets.preview(state, rows, {slot["AudioMixPreset@0"]: ""})
        self.assertEqual(list(result["values"].values()), [""])
        nvidia = {slot["DxrDenoiser@0"]: "DLSS Ray Reconstruction"}
        for vendor, held in (("nvidia", []), ("amd", ["Ray Tracing Denoiser"])):
            found = dict(specifics.STRANGER, vendor=vendor)
            self.assertEqual(presets.preview(state, rows, nvidia, found=found)["held"]["system"], held)
        with self.assertRaises(ValueError):
            presets.preview(state, rows, {slot["AudioMixPreset@0"]: "headphones_cer"})


@unittest.skipUnless(os.environ.get("COD26_PACK"), "requires the private archive")
class Archive(unittest.TestCase):
    def test_every_standard_row_is_editable_or_explained(self):
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        state = editor.model(data)
        controls = state["controls"]
        rows = [p for p in state["pages"] if p["rid"].startswith("S")] + \
               [p for p in state["extras"] if p["standard"]]
        unexplained, editable = [], 0
        for p in rows:
            c = controls[p["ids"][0]] if p["ids"] else None
            open_row = c and p["evidence"] not in ("candidate", "shared", "none") and c["access"] == "EDIT"
            if p.get("role") == "pending":
                self.assertFalse(open_row, p["rid"])
            elif open_row:
                editable += 1
            elif "role" not in p:
                unexplained.append(p["rid"])
        self.assertEqual(unexplained, [])
        self.assertEqual(editable, 297)
        for rid in ("S033", "S097", "S105", "S160", "S185", "S264", "S316", "S317", "S320", "S328",
                    "S332", "S343", "S349", "O071", "O077", "S075", "S078", "S200", "S215", "S315"):
            page = next(p for p in rows if p["rid"] == rid)
            self.assertEqual(controls[page["ids"][0]]["access"], "EDIT", rid)

    def test_standard_extra_rows_survive_share_and_import(self):
        from test_stage import alternate
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        state = editor.model(data)
        extra = {sid for p in state["extras"] if p["standard"] for sid in p["ids"]}
        edits = {}
        for e in stage.inspect(data)["controls"]:
            sid = editor.key(e)
            if sid in extra and state["controls"][sid]["access"] == "EDIT":
                edits[sid] = str(alternate(e)).lower() if e["kind"] == "bool" else str(alternate(e))
        self.assertGreaterEqual(len(edits), 39)
        out = editor.assemble(data, None, dict(edits=edits, copies=[]))[0]
        shared = live.read_players_zip(live.shared_zip(out))[1]
        values = presets.recorded(editor.model(shared), editor.records(shared))
        result = presets.preview(state, editor.records(data), values, theirs=editor.records(shared))["values"]
        self.assertEqual([sid for sid, v in edits.items() if (float(result[sid]) != float(v)
                          if state["controls"][sid]["kind"] == "f32" else result[sid] != v)], [])


if __name__ == "__main__":
    unittest.main()
