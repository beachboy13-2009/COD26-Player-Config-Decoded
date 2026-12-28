"""Exercise the full reference layout using invented values. No saved profiles needed."""
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock
import zipfile

import live
import menu_editor as editor
import presets
import stage
import standard
from menu_paths import signature
from test_companions import FLAG, TARGET, config as paired
from test_proven import DELAY_PAD, DELAY_KBM, MAIN, SYSTEM, VEHICLE, VEHICLE_F32, LIMIT, proven
from test_restore_backup import ACCOUNT, Base, LONG, NINE, KEYBINDS, plant_stores, tree
from test_stage import example, item, frame, alternate
from test_experimental import alternate_trial
from player_text import typed


def layout():
    with (Path(__file__).resolve().parents[1] / "data/editor-coverage.csv").open(encoding="utf8") as f:
        return {(r["store"], int(r["section"]), r["key"], r["type"],
                 int(r["descriptor_a"]), int(r["descriptor_b"])): r for r in csv.DictReader(f)}


def synthetic():
    """Rebuild all 1,191 signatures from public metadata, including unlinked and alternate records."""
    data = example()
    groups = defaultdict(list)
    for sig in layout():
        name, section, key, kind, a, b = sig
        rule = stage.RULES.get(sig[:4], {})
        domain = rule.get("domain", "")
        if domain.startswith("one of "):
            value = domain[7:].split(", ")[0]
        elif " to " in domain:
            value = domain.split(" to ")[0]
        else:
            value = dict(bool="false", string="sample", text="PRIVATE_DEVICE", enum="A").get(kind, "0")
        if key in ("123E1F55@2", "68573C1D@2"):
            value = "default"
        if not section:
            hint = domain if rule.get("basis") == "native" else {
                "i32": "0 to 1", "f32": "0.0 to 1.0", "enum": "one of A, B"}.get(kind, "")
            if kind == "f32":
                value = format(float(value), ".6f")
            comment = " // " + hint if hint and hint != "boolean" else ""
            groups[name].append(f"{key};{a};{b} = {value}{comment}\r\n".encode())
            continue
        uid, scope = key.split("@")
        tag = dict(bool=1, u8=3, i32=6, word32=7, f32=8, string=9, opaque16=10, opaque8=11)[kind]
        if kind == "string":
            raw = value.encode() + b"\0"
        elif kind == "f32":
            raw = struct.pack("<f", float(value))
        elif kind == "i32":
            raw = struct.pack("<i", int(value))
        else:
            raw = bytes({1: 1, 3: 1, 7: 4, 10: 16, 11: 8}[tag])
        groups[name].append(item(int(uid, 16), tag, raw, a, b, int(scope)))
    for name, parts in groups.items():
        data[name] = (frame(*parts) + frame() if name in stage.PROFILES
                      else b"\xef\xbb\xbf1\r\n// PRIVATE_COMMENT\r\n" + b"".join(parts))
    return data


def all_routes(data):
    """Exercise every portable signature with a different, valid value."""
    controls = editor.model(data)["controls"]
    standard_values = {editor.key(e): str(alternate(e)).lower() if e["kind"] == "bool" else str(alternate(e))
                       for e in stage.inspect(data)["controls"] if not controls[editor.key(e)].get("local")}
    trials = {s: alternate_trial(c) for s, c in controls.items() if c.get("trial") and c["access"] != "EDIT"}
    copied = {s: "other" if c["kind"] == "string" else "1" for s, c in controls.items()
              if c["access"] == "COPY ONLY" and not c.get("trial")}
    result, _ = editor.assemble(data, None, dict(edits=standard_values, copies=[], experimental=trials))
    rows = editor.records(result)
    updates = defaultdict(dict)
    for sid, raw in copied.items():
        row = rows[sid]
        updates[row["file"]][stage.identity(row)] = stage.payload(row, typed(row["kind"], raw))
    for name, edits in updates.items():
        result[name] = stage.patch_store(name, result[name], edits)
    return result, standard_values, trials, copied


def inventory(data):
    """Start with every source record and every page, independently of the import catalog."""
    rows, state = editor.records(data), editor.model(data)
    controls = state["controls"]
    pages = [p for p in state["pages"] if p["rid"].startswith("S")]
    pages += [p for p in state["extras"] if p["standard"]]
    visible = [p for p in pages if p.get("role") != "offmenu"]
    return rows, controls, pages, visible


def audit(data, out):
    rows, controls, pages, visible = inventory(data)
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["row", "label", "visibility", "role", "link", "variant", "store", "section", "key",
                     "kind", "A", "B", "name evidence", "writer", "experimental", "import", "share"])
    linked = set()
    for p in pages + [dict(ids=sorted(set(rows) - {sid for p in pages for sid in p["ids"]}))]:
        rid = p.get("rid", "")
        for n, sid in enumerate(p["ids"] or [None], 1):
            c = controls.get(sid, {})
            if sid:
                linked.add(sid)
            policy = "no assignment"
            if c.get("portable"):
                policy = c.get("local") or ("donor" if c["access"] == "COPY ONLY" else "direct")
                if c["portable"].get("native"):
                    policy = "native only"
            elif sid:
                policy = c.get("local") or ("no writer" if c["access"] == "READ ONLY" else "no approved slot")
            visibility = "standard" if p in visible else "off menu" if rid else "outside standard"
            writer.writerow([rid, p.get("label"), visibility, p.get("role"), p.get("evidence"), n if rid and sid else "",
                             *(signature(rows[sid]) if sid else [""] * 6), c.get("confidence"), c.get("access"),
                             bool(c.get("trial")), policy, presets.shareable(c)])
    assert linked == set(rows)


def raw_map(data):
    return {(signature(r), r.get("tag")): r["raw_le"] for r in editor.records(data).values()}


class Coverage(unittest.TestCase):
    def test_menu_and_source_accounting(self):
        data = synthetic()
        rows, controls, pages, visible = inventory(data)
        expected = layout()
        self.assertEqual({signature(r) for r in rows.values()}, set(expected))
        self.assertEqual(len(rows), 1191)
        self.assertEqual(Counter(c["access"] for c in controls.values()),
                         {"EDIT": 544, "COPY ONLY": 113, "READ ONLY": 534})
        self.assertEqual(sum(bool(c.get("trial")) for c in controls.values()), 332)
        self.assertEqual((len(pages), len(visible)), (413, 395))
        self.assertEqual(sum(bool(p["ids"]) for p in visible), 361)
        self.assertEqual(sum("portable" in c for c in controls.values()), 372)
        self.assertEqual(sum(presets.shareable(c) for c in controls.values()), 868)
        self.assertEqual(sum(bool(c.get("risky")) for c in controls.values()), 48)
        self.assertEqual(sum(p.get("role") == "pending" for p in visible), 28)
        editable = [p for p in visible if not p.get("role")]
        self.assertEqual(len(editable), 332)
        for p in editable:
            self.assertEqual(controls[p["ids"][0]]["access"], "EDIT", p["rid"])
            self.assertNotIn(p["evidence"], {"candidate", "shared", "none"})
        for p in pages:
            for sid in p["ids"]:
                r, c = rows[sid], controls[sid]
                self.assertIn(signature(r), standard.PAGES[p["rid"]][1])
                if p["evidence"] in {"candidate", "shared", "none"} or c.get("local") == "game":
                    continue
                if c["access"] != "READ ONLY":
                    self.assertIn("portable", c, (p["rid"], sid))
        for sid, r in rows.items():
            c = controls[sid]
            self.assertEqual(c["access"], {"direct":"EDIT", "copy only":"COPY ONLY",
                                           "read only":"READ ONLY"}[expected[signature(r)]["mode"]])
            if c.get("portable"):
                self.assertTrue(signature(r) in presets.NATIVE_IMPORT or signature(r) in presets.EXTRA_MENU or any(
                    sid in p["ids"] and p["evidence"] not in {"candidate", "none", "shared"}
                    for p in pages), sid)
        out = io.StringIO()
        audit(data, out)
        self.assertGreater(len(out.getvalue().splitlines()), 1191)

    def test_all_direct_writes_and_portable_round_trip(self):
        data = synthetic()
        edits = {editor.key(e): str(alternate(e)).lower() if e["kind"] == "bool" else str(alternate(e))
                 for e in stage.inspect(data)["controls"]}
        self.assertEqual(len(edits), 544)
        source, report = editor.assemble(data, None, dict(edits=edits, copies=[]))
        self.assertEqual(len(report["changes"]), 546)
        state, rows = editor.model(data), editor.records(data)
        values = presets.read_share(live.shared_zip(source))
        result = presets.preview_share(state, rows, values)
        included = {sid for sid, c in state["controls"].items() if not c.get("local") and c["access"] == "EDIT"}
        picked = {sid:v for sid,v in result["values"].items() if state["controls"][sid]["current"] != v}
        self.assertEqual(len(included), 520)
        self.assertEqual(set(picked), included)
        self.assertFalse(result["omissions"])
        out, _ = editor.assemble(data, None, dict(edits=picked, copies=[]))
        before, donor, after = map(raw_map, (data, source, out))
        self.assertEqual(before.keys(), donor.keys())
        changed = {(signature(rows[s]), rows[s].get("tag")) for s in included}
        # Importing either standard delay must reproduce the paired string too.
        changed.update((signature(row), row["tag"]) for row in rows.values()
                       if row["key"] in ("123E1F55@2", "68573C1D@2"))
        self.assertEqual(after, {k: donor[k] if k in changed else v for k, v in before.items()})
        self.assertTrue(all(out[n] == data[n] for n in stage.EXTRA))

    def test_share_all_supported_routes_without_changing_other_bytes(self):
        original = synthetic()
        source, direct, trials, copied = all_routes(original)
        sent = live.shared_zip(source)
        values = presets.read_share(sent)
        self.assertEqual(len(values), 868)
        self.assertTrue(all(isinstance(v, str) for v in values.values()))
        model, rows = editor.model(original), editor.records(original)
        result = presets.preview_share(model, rows, values)
        self.assertFalse(result["omissions"])
        self.assertEqual(set(result["values"]), set(direct) | set(trials) | set(copied))
        self.assertEqual(set(result["experimental"]), set(trials))
        self.assertEqual(result["choices"].keys(), copied.keys())
        self.assertEqual((len(direct), len(trials), len(copied)), (520, 308, 40))
        request = dict(edits={k:result["values"][k] for k in direct}, copies=[],
                       experimental={k:result["values"][k] for k in trials}, choices=result["choices"])
        out, report = editor.assemble(original, None, request)
        self.assertEqual(len(report["changes"]), 870)  # plus the two paired delay tokens
        self.assertEqual(out, source)
        self.assertEqual(live.shared_zip(out), sent)

    def test_existing_v1_share_and_restricted_records(self):
        data = synthetic()
        model, rows = editor.model(data), editor.records(data)
        controls = model["controls"]
        legacy = {c["portable"]["slot"]: c["current"] for c in controls.values()
                  if c.get("portable") and not c["portable"].get("native")
                  and not c.get("local") and c["access"] == "EDIT"}
        self.assertEqual(len(legacy), 343)
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            z.writestr(presets.SHARE_FILE, stage.canonical(dict(format="cod26-settings-v1", values=legacy)))
        values = presets.read_share(stream.getvalue())
        self.assertEqual(values, legacy)
        self.assertEqual(len(presets.preview_share(model,rows,values)["values"]), len(legacy))
        slot = controls[DELAY_PAD]["portable"]["slot"]
        for deny in (dict(risky=True), dict(local="player"), dict(confidence="unidentified")):
            restricted = dict(model, controls=dict(controls))
            restricted["controls"][DELAY_PAD] = dict(controls[DELAY_PAD], **deny)
            self.assertNotIn(slot, presets.collect_share(restricted,rows)[0])
        self.assertFalse(any(presets.shareable(c) for c in controls.values()
                             if c.get("local") or c.get("risky") or c["confidence"] == "unidentified"))

    def test_shared_trial_requires_exact_signature_and_valid_value(self):
        data = synthetic()
        model, rows = editor.model(data), editor.records(data)
        sid = MAIN + "/1/D4261084@0/f32"
        slot = presets.SHARE_SLOTS[signature(rows[sid])][0]
        for invalid in ("121", "nan", "true", "hold_melee"):
            rejected = presets.preview_share(model, rows, {slot:invalid})
            self.assertFalse(rejected["values"])
            self.assertEqual(len(rejected["omissions"]), 1)
            self.assertEqual(rejected["omissions"][0]["reason"], "Shared value is unsupported by your version")
        for change in (dict(B=123), dict(section=2), dict(key="D4261084@1"), dict(tag="0xFF")):
            different = dict(rows)
            different[sid] = dict(rows[sid], **change)
            rejected = presets.preview_share(model, different, {slot:"120"})
            self.assertFalse(rejected["values"])
            reason = ("Incompatible record layout in your current profile" if "tag" in change
                      else "Setting not available in your current player profile")
            self.assertEqual(rejected["omissions"][0]["reason"], reason)
        self.assertEqual(presets.preview_share(model, rows, {slot:"120"})["experimental"], [sid])


class Restrictions(unittest.TestCase):
    def test_promoted_donors_and_forged_payloads(self):
        base = proven()
        original = item(0x1E790B0B, 9, b"long\0", 21780, 11445, 0)
        for token in (b"hold_melee", b"unlistedToken", b"arbitrary text"):
            record = item(0x1E790B0B, 9, token + b"\0", 21780, 11445, 0)
            donor = dict(base)
            donor[MAIN] = base[MAIN].replace(original, record)
            rows = editor.records(donor)
            self.assertNotEqual(rows[DELAY_PAD]["value"], "long")
            with self.assertRaises(ValueError):
                presets.donor_record(rows[DELAY_PAD])
            for plan in (dict(edits={}, copies=[DELAY_PAD]),
                         dict(edits={}, copies=[], choices={DELAY_PAD: {"choice": record.hex()}})):
                with self.assertRaises(ValueError):
                    editor.assemble(base, donor, plan)
            values = presets.recorded(editor.model(donor), rows)
            result = presets.preview(editor.model(base), editor.records(base), values, private=True)
            self.assertNotIn(DELAY_PAD, result["values"])

    def test_mismatched_flag_and_alternate_scope(self):
        for a, scope in ((57751, 0), (57752, 1)):
            data = paired()
            data[MAIN] = data[MAIN].replace(item(0xE2482BDC, 1, bytes(1), 57752, 48403, 0),
                                            item(0xE2482BDC, 1, bytes(1), a, 48403, scope))
            key = FLAG.replace("@0", "@" + str(scope))
            self.assertIn(key, editor.records(data))
            with self.assertRaises(ValueError):
                editor.assemble(data, None, dict(edits={TARGET:"false"}, copies=[], companions={key:"true"}))

    def test_restricted_share_schema(self):
        data = synthetic()
        model, rows = editor.model(data), editor.records(data)
        values = presets.read_share(live.shared_zip(data))
        slot = model["controls"][DELAY_PAD]["portable"]["slot"]
        system = next(c["portable"]["slot"] for c in model["controls"].values()
                      if c.get("portable") and c.get("local"))
        with self.assertRaises(ValueError):
            presets.preview_share(model, rows, {system: "0"})
        restored = presets.preview_share(model, rows, {slot: "short"})
        self.assertEqual(restored["values"], {DELAY_PAD: "short"})
        self.assertEqual(set(restored["choices"]), {DELAY_PAD})
        self.assertFalse(presets.preview_share(model, rows, {slot: "unlistedToken"})["values"])
        self.assertFalse(presets.preview_share(model, rows, {slot: "hold_melee"})["values"])
        for payload in (dict(values, bogus="x"), {slot: {"choice": "12"}}, {slot: 3}, {}):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as z:
                z.writestr(presets.SHARE_FILE, stage.canonical(dict(format=presets.SHARE_VERSION, values=payload)))
            with self.assertRaises(ValueError):
                presets.read_share(stream.getvalue())

    def test_protected_and_off_menu_gaps(self):
        _, controls, _, _ = inventory(synthetic())
        melee = [c for c in controls.values() if c["key"][:8] in {"60F29094", "94A393E2"}]
        self.assertEqual(len(melee), 16)
        for c in melee:
            self.assertEqual(c["access"], "READ ONLY")
            self.assertFalse(c.get("portable") or c.get("trial"))
        keys = {"123E1F55@2", "68573C1D@2", "2ADC37B0@1",
                "C207E27F@1", "A85884AD@0",
                "ConfigCloudStorageEnabled@0"}
        found = {c["key"] for c in controls.values() if c["key"] in keys and c["access"] == "READ ONLY"
                 and not c.get("portable")}
        self.assertEqual(found, keys)


class Routes(Base):
    def test_share_preview_counts_pending_and_private_exclusions(self):
        data = synthetic()
        root = plant_stores(self.tmp / "sender", data)
        original = tree(root)
        app = self.ready(root)
        send, _ = self.start_http(app)
        sid = MAIN + "/1/D4261084@0/f32"
        body = {"changes":dict(edits={}, copies=[], experimental={sid:"120"})}
        status, summary = send("share-preview", body)
        self.assertEqual(status, 200, summary)
        self.assertEqual(summary["total"], sum(summary["counts"].values()))
        self.assertEqual(summary["total"] + len(summary["omitted"]), 1191)
        self.assertNotIn(sid, {item["id"] for item in summary["omitted"]})
        status, shared = send("share", body)
        self.assertEqual(status, 200)
        sheet = presets.read_share_sheet(shared)
        self.assertEqual(set(sheet), {"format", "values"})
        self.assertEqual(sheet["format"], "cod26-settings-v2")
        values = presets.read_share(shared)
        self.assertEqual(len(values), summary["total"])
        status, preview = send("restore", shared, "application/zip")
        self.assertEqual(status, 200)
        self.assertEqual(preview["privacy"], ["risky", "unidentified"])
        self.assertIn(sid, preview["experimental"])
        self.assertEqual(preview["values"][sid], "120")
        self.assertFalse(preview["omissions"])
        self.assertEqual(tree(root), original)

    def test_share_preset_exclusions_travel_with_the_zip(self):
        data = synthetic()
        model, rows = editor.model(data), editor.records(data)
        values, summary = presets.collect_share(model, rows)
        self.assertIn("risky", summary["privacy"])
        self.assertIn("presetCounts", summary)
        mouse = "Keyboard & Mouse|Mouse"
        self.assertGreater(summary["categoryCounts"][mouse], 0)
        fewer, extra = presets.collect_share(model, rows, [mouse])
        self.assertLess(len(fewer), len(values))
        self.assertEqual(extra["presets"], [mouse])
        self.assertIn(mouse, extra["exclusions"])
        self.assertTrue(all(not ({mouse} & presets.share_category_tags(model, sid))
                            or sid in {item["id"] for item in extra["omitted"]}
                            for sid in model["controls"]))
        shared = presets.share_zip(model, rows, [mouse])
        sheet = presets.read_share_sheet(shared)
        self.assertIn(mouse, sheet["exclusions"])
        self.assertEqual(sheet["values"], fewer)
        preview = presets.preview_share(model, rows, sheet["values"], sheet["exclusions"])
        self.assertIn(mouse, preview["presets"])
        self.assertFalse(any(mouse in presets.share_category_tags(model, sid) for sid in preview["values"]))
        gfx = "Graphics|Display"
        self.assertIn(gfx, presets.share_category_ids(model))
        self.assertFalse(any("October menu" in key for key in presets.share_category_ids(model)))
        self.assertEqual(summary["catalog"][0]["group"], "Keyboard & Mouse")
        legacy = io.BytesIO()
        with zipfile.ZipFile(legacy, "w") as z:
            z.writestr(presets.SHARE_FILE, stage.canonical(dict(format=presets.SHARE_VERSION, values=values)))
        self.assertEqual(presets.read_share(legacy.getvalue()), values)

    def test_generate_share_cross_account_import_generate_decode(self):
        source = proven()
        source[KEYBINDS] = LONG
        sender = self.ready(plant_stores(self.tmp / "sender", source))
        send, _ = self.start_http(sender)
        edits = {VEHICLE:"wide", LIMIT:"65536", DELAY_PAD:"medium", DELAY_KBM:"medium"}
        plan = dict(edits=edits, copies=[])
        status, trial = send("build", plan)
        self.assertEqual(status, 200, trial)
        generated = stage.read_snapshot(sender.session.root / trial["trial"] / "staged.zip")[1]
        status, shared = send("share", {"changes": plan})
        self.assertEqual(status, 200)
        self.assertEqual(presets.read_share(shared), presets.read_share(live.shared_zip(generated)))
        self.assertEqual(generated[KEYBINDS], LONG)
        other = proven()
        other[KEYBINDS] = NINE
        other[MAIN] = other[MAIN][:1] + item(0x1337, 11, b"KEEPTHIS") + other[MAIN][1:]
        root = plant_stores(self.tmp / "receiver", other, "9876543")
        before = tree(root)
        receiver = self.ready(root)
        send, _ = self.start_http(receiver)
        status, preview = send("restore", shared, "application/zip")
        self.assertEqual(status, 200, preview)
        self.assertFalse(preview["match"]["player"])
        self.assertFalse(preview["omissions"])
        chosen = {sid: v for sid, v in preview["values"].items() if v != receiver.session.model["controls"][sid]["current"]}
        self.assertEqual(chosen, edits)
        for unchecked in (None, DELAY_KBM):
            picked = {s:v for s,v in chosen.items() if s != unchecked}
            status, trial = send("build", dict(edits=picked, copies=[]))
            self.assertEqual(status, 200, trial)
            folder = receiver.session.root / trial["trial"]
            after = stage.read_snapshot(folder / "staged.zip")[1]
            self.assertEqual(after, editor.assemble(other, None, dict(edits=picked, copies=[]))[0])
            old, new, donor = map(editor.records, (other, after, generated))
            self.assertEqual(raw_map(other).keys(), raw_map(after).keys())
            for sid in old:
                self.assertEqual(new[sid]["raw_le"], (donor if sid in picked else old)[sid]["raw_le"], sid)
            self.assertEqual(new[VEHICLE_F32]["raw_le"], old[VEHICLE_F32]["raw_le"])
            self.assertEqual(after[KEYBINDS], NINE)
        self.assertEqual(tree(root), before)

    def test_archive_import_reports_remaining_differences_without_values(self):
        donor = proven()
        donor[MAIN] = donor[MAIN].replace(item(0x1E790B0B, 9, b"long\0", 21780, 11445, 0),
                                          item(0x1E790B0B, 9, b"short\0", 21780, 11445, 0))
        donor[SYSTEM] += b"// DO NOT MODIFY\r\nPrivateUnknown@0;1;2 = PRIVATE_STRING\r\n"
        donor[SYSTEM] = donor[SYSTEM].replace(b"0.500000 //", b"0.50 //")
        donor[KEYBINDS] = LONG
        plant_stores(self.live, donor)
        _, saved, _ = self.eligible_backup()
        dest = proven()
        dest[MAIN] = dest[MAIN][:1] + item(0x1337, 11, b"KEEPTHIS") + dest[MAIN][1:]
        dest[KEYBINDS] = NINE
        app = self.ready(plant_stores(self.live, dest))
        send, _ = self.start_http(app)
        status, preview = send("restore", {"archive":saved["id"]})
        self.assertEqual(status, 200, preview)
        self.assertTrue(preview["match"]["player"])
        self.assertEqual(preview["values"][DELAY_PAD], "short")
        self.assertIn(DELAY_PAD, preview["choices"])
        for marker in ("PrivateUnknown", "PRIVATE_STRING", "KEEPTHIS"):
            self.assertNotIn(marker, json.dumps(preview))
        notes = json.dumps(preview["omissions"])
        for marker in ("Source only", "Destination only", "formatting retained", KEYBINDS):
            self.assertIn(marker, notes)
        status, trial = send("build", dict(edits={}, copies=[], choices=preview["choices"]))
        self.assertEqual(status, 200, trial)
        after = stage.read_snapshot(app.session.root / trial["trial"] / "staged.zip")[1]
        self.assertEqual(editor.records(after)[DELAY_PAD]["value"], "short")
        self.assertEqual(after[SYSTEM], dest[SYSTEM])
        self.assertEqual(after[KEYBINDS], NINE)

    def test_native_components_with_and_without_parent_changes(self):
        data = proven()
        data[SYSTEM] += (b"WaterWaveWetness@0;57752;20945 = true\r\n"
                         b"WaterCausticsMode@0;41499;11445 = Low Quality // one of Off, Low Quality, High Quality\r\n")
        app = self.ready(plant_stores(self.live, data))
        send, _ = self.start_http(app)
        approved = {sig[2]:sid for sid, row in editor.records(data).items()
                    if (sig := signature(row)) in presets.NATIVE_IMPORT}
        self.assertEqual(len(approved), 4)
        for both in (False, True):
            changes = {"ReflectionProbeHalfResolution@0":"false", "WaterCausticsMode@0":"Off"}
            if both:
                changes.update({"ReflectionProbeRelighting@0":"1", "WaterWaveWetness@0":"false"})
            edits = {approved[k]:v for k,v in changes.items()}
            out = editor.assemble(data, None, dict(edits=edits, copies=[]))[0]
            root = plant_stores(self.tmp / ("both" if both else "one"), out)
            status, preview = send("restore", live.folder_zip(root), "application/zip")
            self.assertEqual(status, 200, preview)
            chosen = {k:v for k,v in preview["values"].items() if app.session.model["controls"][k]["current"] != v}
            self.assertEqual(chosen, edits)
            self.assertNotIn("companions", preview)
            self.assertFalse(preview["omissions"])
            self.assertEqual(editor.assemble(data, None, dict(edits=chosen, copies=[]))[0], out)
            values = presets.read_share(live.shared_zip(out))
            shared = presets.preview_share(app.session.model, editor.records(data), values)
            self.assertEqual({s:v for s,v in shared["values"].items()
                              if app.session.model["controls"][s]["current"] != v}, edits)


if __name__ == "__main__":
    if sys.argv[1:] == ["--coverage"]:
        audit(synthetic(), sys.stdout)
    else:
        unittest.main()
