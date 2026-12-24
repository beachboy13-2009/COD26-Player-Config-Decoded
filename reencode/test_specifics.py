"""Imports keep game-written values and, from another PC or player, its specifics. Share strips identity.
Synthetic, anonymized stores only."""
import copy
import http.client
import io
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest import mock
from urllib.parse import urlsplit
import zipfile

import live
import menu_editor as editor
import presets
import specifics
import stage
from test_presets import folder_zip
from test_stage import example, item

MAIN, SYSTEM, LOCAL = stage.PROFILES[0], live.SYSTEM, "g.cod26.1.0.l.txt"
X = "g.cod26.1.0.b/1/3FBBBA5C@1/f32"
VOLUME = SYSTEM + "/0/Volume@0/f32"
VRAM = SYSTEM + "/0/VideoMemoryScaleMP@0/f32"
REFLEX = SYSTEM + "/0/NvidiaReflex@0/enum"
UPSCALER = SYSTEM + "/0/AATechniquePreferredMP@0/enum"
MIC = LOCAL + "/0/MicrophoneVolume@0/f32"
STAMP = MAIN + "/1/685978DB@0/word32"
EULA = MAIN + "/1/B2153D95@1/bool"
LOGGING = MAIN + "/1/4772421C@0/i32"


def system(n, gpu=b"Example NVIDIA GPU", volume=b"0.500000", vram=b"0.700000", reflex=b"Enabled", aa=b"DLSS",
           extra=b""):
    """A system text for PC n. Device, monitor and GPU names are placeholders."""
    return (b"\xef\xbb\xbf1\r\n// note\r\n" + (b"Volume@0;14317;21371 = " + volume + b" // 0.000000 to 1.000000\r\n"
            if volume else b"") +
            b"// Speaker device requested by the user\r\n"
            b"SoundOutputDevice@0;2059;35888 = {0.0.0.00000000}.{00000000-0000-0000-0000-00000000000%d}\r\n" % n +
            b"// Monitor name of the monitor used to display the game\r\n"
            b"Monitor@0;2059;35888 = Example Monitor %d\r\n" % n +
            b"VideoMemoryScaleMP@0;59710;7707 = " + vram + b" // 0.000000 to 2.000000\r\n"
            b"NvidiaReflex@0;33761;11445 = " + reflex + b" // one of Disabled, Enabled, Enabled + boost\r\n"
            b"AATechniquePreferredMP@0;47961;48403 = " + aa + b" // one of SMAA, DLSS, XeSS, FSR AA\r\n"
            b"// DO NOT MODIFY. Last used GPU\r\n"
            b"LastUsedGPU@0;56178;35888 = " + gpu + b" %d\r\n" % n +
            b"DetectedMemoryAmountMB@0;38495;7764 = %d // -2147483648 to 2147483647\r\n" % (1024 * n) +
            b"// DO NOT MODIFY. Detected cores\r\n"
            b"DetectedCores@0;38495;7764 = %d // -2147483648 to 2147483647\r\n" % (4 * n) +
            b"ConfigCloudStorageEnabled@0;57752;20945 = false\r\n" + extra)


def config(n, x=2.5, unknown=b"ABC123!?", mic=b"1.000000", stamp=1700000064, logging=4, eula=True, otp=True,
           changed_aim=False, favorite=110, offline=False, tpm=0, **text):
    stores = example()
    stores[SYSTEM] = system(n, **text)
    stores[LOCAL] += b"MicrophoneVolume@0;7333;21371 = " + mic + b" // 0.000000 to 4.000000\r\n"
    game = (item(0x685978DB, 7, struct.pack("<I", stamp), 29045, 7764, scope=0) +
            item(0x4772421C, 6, struct.pack("<i", logging), 6165, 19513, scope=0) +
            item(0xB2153D95, 1, bytes([eula]), 57752, 48403) +
            item(0x1393DA89, 1, bytes([otp]), 57752, 48403, scope=0) +
            item(0xE2482BDC, 1, bytes([changed_aim]), 57752, 48403, scope=0) +
            item(0x18C252B8, 6, struct.pack("<i", favorite), 6165, 7764, scope=0) +
            item(0x09677993, 1, bytes([offline]), 57752, 48403, scope=0) +
            item(0x20945217, 6, struct.pack("<i", tpm), 6165, 7764, scope=0))
    stores[MAIN] = (b"\x01" + game + stores[MAIN][1:]).replace(
        b"\x00\x00\x20\x40", stage.payload(dict(kind="f32"), x)).replace(b"ABC123!?", unknown)
    return stores


def changed(result, base):
    current = editor.model(base)["controls"]
    return {k: v for k, v in result["values"].items() if v != current[k]["current"]}


MINE = config(1)
AMD = config(1, gpu=b"Example Radeon GPU")
THEIRS = config(2, x=1.75, unknown=b"ZZZ999!!", volume=b"0.250000", vram=b"0.300000", mic=b"3.000000",
                reflex=b"Disabled", aa=b"XeSS", stamp=1700999488, logging=15, eula=False, otp=False,
                changed_aim=True, favorite=7, offline=True)
ACCOUNT_FLAGS = ["AcceptedEULA (EULA acceptance)", "AppearOffline (appear offline to friends)",
                 "HasEverSeen_CODAccountOTP (two-factor one-time password prompt seen)", "Store favorites"]
THEIRS[stage.EXTRA[-1]] = b"codk" + bytes([1, 2, 3, 4, 5])
FOREIGN = ("Example NVIDIA GPU 2", "Example Monitor 2", "00000000002", "ZZZ999", "2048")


class Listing(unittest.TestCase):
    def test_list_loads_with_the_agreed_scopes(self):
        listed = specifics.LISTED
        self.assertEqual({r["scope"] for r in listed.values()}, set(specifics.SCOPES))
        self.assertTrue(all(r["file"] in stage.PROFILES for r in listed.values() if r["scope"] == "player"))
        for name in ("LastUsedGPU", "GPUDriverVersion", "DetectedFrequencyGHz", "DetectedMemoryAmountMB",
                     "RendererWorkerCount", "LastSavedDriveType", "DisableHWChangeDetection", "RecommendedSet",
                     "ESSDI", "Monitor", "ConfigCloudStorageEnabled"):
            self.assertEqual(listed[(SYSTEM, name)]["scope"], "game")
        for uid in ("685978DB", "39662B74", "4772421C", "1FB4D3E6", "8AD3AEBF"):
            self.assertEqual(listed[(MAIN, uid)]["scope"], "game")
        for name in ("SoundOutputDevice", "SoundInputDevice", "VoiceOutputDevice", "GPUName", "Resolution",
                     "RefreshRate"):
            self.assertEqual((listed[(SYSTEM, name)]["scope"], listed[(SYSTEM, name)]["vendors"]), ("system", {}))
        # Settings the player chooses import normally.
        for name in ("VideoMemoryScaleMP", "HDR", "DisplayGamma", "AudioWantedChannelsNumber", "MicThreshold",
                     "WindowsSonicEnable", "AspectRatio", "DisplayMode", "UserEcoLowBatteryModeUI"):
            self.assertNotIn((SYSTEM, name), listed)
        for name in ("MicrophoneVolume", "VoiceInputVolume", "Brightness", "Display Gamma", "HDRGamma", "HDRMaxLum",
                     "HDRMinLum", "TargetRefreshRate", "AudioMixPreset", "VoiceInputDevice", "ImmersePersonalization"):
            self.assertNotIn((LOCAL, name), listed)
        # Device, monitor and GPU names are never editable, so a draft cannot reach them either.
        self.assertFalse({k for k in stage.RULES if (k[0], k[2].rsplit("@", 1)[0]) in listed
                          and k[3] in ("string", "text")})

    def test_account_flags_and_setting_companions(self):
        rows = {r["key"]: r for r in stage.parse_store(MAIN, MINE[MAIN])[0]}
        found = {k: specifics.entry(rows[k]) for k in ("B2153D95@1", "1393DA89@0", "18C252B8@0", "E2482BDC@0")}
        self.assertEqual([(f or {}).get("scope") for f in found.values()], ["player", "player", "player", None])
        self.assertEqual([found[k]["share"] for k in ("B2153D95@1", "18C252B8@0")], ["blank", "-1"])
        self.assertEqual(found["1393DA89@0"]["title"], ACCOUNT_FLAGS[2])
        for name in ("IsBrNew", "HasEverPlayed_MP", "codeOfConductAcceptedVersion", "phoneVerificationRestartPending",
                     "haseverseenagewarningpopup", "hasEnrolledInAimAssistExperiment", "PercentCompleteMP"):
            self.assertEqual(specifics.LISTED[(MAIN, name)]["scope"], "player", name)
        for name in ("codHQLastPlayedGame", "InitialGameMode", "loadingScreen_is_hint_overlay_hidden",
                     "PlaylistDetailsHide"):
            self.assertEqual(specifics.LISTED[(MAIN, name)]["scope"], "game", name)
        self.assertEqual(specifics.LISTED[(MAIN, "SubtitlesFTUEVideo")]["scope"], "player")
        self.assertEqual((specifics.LISTED[(MAIN, "AppearOffline")]["scope"],
                          specifics.LISTED[(MAIN, "AppearOffline")]["share"]), ("player", "blank"))
        self.assertEqual(specifics.LISTED[(MAIN, "seenTpmAttestationPopupVersion")]["scope"], "system")
        for name in ("SkipSeasonIntroVideo", "CustomLoadScreens0", "CustomLoadScreens1", "CustomLoadScreens2"):
            self.assertFalse({(f, n) for f, n in specifics.LISTED if n == name}, name)
        # The flag the game sets when the player changes aim assist travels with that setting.
        self.assertFalse({n for _, n in specifics.LISTED if n.rstrip("*") in specifics.COMPANIONS})
        self.assertIn("HasPlayerChangedAimAssistSetting", specifics.COMPANIONS)

    def test_flag_patterns_catch_new_flags_only(self):
        def entry(name, file=MAIN):
            row = dict(file=file, key=("0000ABCD@0" if file == MAIN else name + "@0"), label=name, note="")
            return (specifics.entry(row) or {}).get("scope")
        for name in ("HasSeenSeasonPassPopup", "seenStoreBundle", "IsZmNew", "AcceptedPrivacyPolicy",
                     "TwoFactorPromptShown", "HasEverSeen_NewThing", "Camo_unlocked", "PlayerFavoriteItems3"):
            self.assertEqual(entry(name), "player", name)
        for name in ("LastMenuVisited", "codHQLastPlayedMode", "loadingScreen_is_showing_tips"):
            self.assertEqual(entry(name), "game", name)
        for name in ("HasPlayerChangedAimAssistSetting", "MobileQualityPresetOverridden", "ViewHorzSensitivity",
                     "AimAssistType", "LastStandEnabled", "Unassigned field", "Lastingtrail"):
            self.assertIsNone(entry(name), name)
        self.assertEqual(entry("HasSeenSomething", LOCAL), "player")
        rule = specifics.entry(dict(file=MAIN, key="0000ABCD@0", label="IsZmNew", note=""))
        self.assertEqual((rule["title"], rule["share"]), ("IsZmNew (account flag)", "blank"))

    def test_list_refuses_a_companion(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "specifics.tsv"
            path.write_text("file\tname\tscope\tvendor\tmatch\tshare\treason\n"
                            "g.cod26.1.0.b\tHasPlayerChangedAimAssistSetting\tplayer\t\t\tblank\tx\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                specifics.load(path)

    def test_vendor_columns(self):
        vendors = {name: r["vendors"] for (_, name), r in specifics.LISTED.items() if r["vendors"]}
        self.assertEqual(vendors["NvidiaReflex"], {"*": "nvidia"})
        self.assertEqual(vendors["AmdAntilag2"], {"*": "amd"})
        self.assertEqual(vendors["XeSSQuality"], {"*": "intel"})
        self.assertEqual(vendors["AATechniquePreferredMP"], {"DLSS": "nvidia", "FSR AA": "amd", "XeSS": "intel"})
        self.assertTrue(all(vendors[n] == {"*": "nvidia"} for n in vendors if n.startswith(("DLSS", "NVIDIA"))))
        with self.assertRaises(ValueError):
            specifics.vendors("nvidia, DLSS=amd")
        with self.assertRaises(ValueError):
            specifics.vendors("matrox")

    def test_scope_by_name_suffix_and_marker(self):
        rows = {r["key"]: r for r in stage.parse_store(SYSTEM, MINE[SYSTEM])[0]}
        self.assertEqual({k: specifics.scope(r) for k, r in rows.items()},
                         {"Volume@0": None, "SoundOutputDevice@0": "system", "Monitor@0": "game",
                          "VideoMemoryScaleMP@0": None, "NvidiaReflex@0": "system",
                          "AATechniquePreferredMP@0": "system", "LastUsedGPU@0": "game",
                          "DetectedMemoryAmountMB@0": "game", "DetectedCores@0": "game",
                          "ConfigCloudStorageEnabled@0": "game"})
        self.assertEqual(specifics.scope(dict(rows["Volume@0"], key="LastUsedGPU@7")), "game")
        self.assertIsNone(specifics.scope(dict(rows["Volume@0"], file=LOCAL, key="Monitor@0")))
        main = {r["key"]: r for r in stage.parse_store(MAIN, MINE[MAIN])[0]}
        self.assertEqual((specifics.scope(main["685978DB@0"]), specifics.scope(main["3FBBBA5C@1"])), ("game", None))

    def test_model_marks_and_portability(self):
        controls = editor.model(MINE)["controls"]
        self.assertEqual((controls[REFLEX]["local"], controls[REFLEX]["vendor"]), ("system", "nvidia"))
        self.assertEqual(controls[UPSCALER]["vendor"], "choice")
        self.assertEqual((controls[STAMP]["local"], controls[STAMP]["access"]), ("game", "READ ONLY"))
        self.assertTrue(all("portable" in controls[s] for s in (X, VOLUME, VRAM, MIC, REFLEX, UPSCALER)))
        self.assertFalse(any("portable" in c for c in controls.values() if c.get("local") == "game"))
        self.assertNotIn("local", controls[VRAM])


class Rules(unittest.TestCase):
    def rows(self, data):
        return editor.records(data)

    def test_risky_follows_the_list(self):
        controls = editor.model(MINE)["controls"]
        offline, otp = MAIN + "/1/09677993@0/bool", MAIN + "/1/1393DA89@0/bool"
        # Device and monitor names, plain whole numbers and game-only values have no reviewed range here.
        self.assertEqual({sid for sid, c in controls.items() if c.get("risky")}, {REFLEX, UPSCALER, EULA, offline, otp})
        rows = self.rows(MINE)
        memory = rows[SYSTEM + "/0/DetectedMemoryAmountMB@0/i32"]
        self.assertFalse(specifics.risky(memory))
        self.assertTrue(specifics.risky(memory, dict(domain="0 to 1")))
        self.assertTrue(specifics.risky(memory, trial={"basis": "example"}))
        self.assertFalse(specifics.risky(rows[VRAM], dict(domain="0.000000 to 2.000000")))

    def test_vendor_detection(self):
        for name, vendor in ((b"Example NVIDIA GPU", "nvidia"), (b"Example GeForce", "nvidia"),
                             (b"Example Radeon GPU", "amd"), (b"AMD Example", "amd"), (b"Intel(R) Example", "intel"),
                             (b"Example Arc GPU", "intel"), (b"Example GPU", None), (b"", None),
                             (b"Example NVIDIA and Radeon", None)):
            self.assertEqual(specifics.gpu_vendor(self.rows(config(1, gpu=name))), vendor, name)

    def test_same_pc_needs_matching_hardware_and_a_device(self):
        context = lambda a, b, *ids: specifics.context(self.rows(a), self.rows(b), *ids)
        self.assertTrue(context(MINE, config(1, x=1.75, aa=b"XeSS", stamp=5))["same_pc"])
        self.assertFalse(context(MINE, THEIRS)["same_pc"])
        other_device = config(1)
        other_device[SYSTEM] = other_device[SYSTEM].replace(b"00000000001}", b"00000000003}")
        self.assertFalse(context(MINE, other_device)["same_pc"])
        new_gpu = config(1, gpu=b"Example Radeon GPU")
        self.assertFalse(context(MINE, new_gpu)["same_pc"])
        # Blank hardware never counts as a match, so a shared ZIP is always another PC.
        blank = specifics.strip(MINE)
        self.assertFalse(context(blank, blank)["same_pc"])
        self.assertFalse(context(MINE, blank)["same_pc"])
        self.assertTrue(context(MINE, MINE, "111", "111")["same_player"])
        self.assertFalse(context(MINE, MINE, "111", "222")["same_player"])
        self.assertFalse(context(MINE, MINE, None, None)["same_player"])

    def test_held(self):
        rows = {r["key"]: r for r in stage.parse_store(SYSTEM, MINE[SYSTEM])[0]}
        reflex, aa, device, volume = (rows[k] for k in ("NvidiaReflex@0", "AATechniquePreferredMP@0",
                                                        "SoundOutputDevice@0", "Volume@0"))
        other = lambda vendor: dict(specifics.STRANGER, vendor=vendor)
        same = dict(same_pc=True, same_player=True, vendor="amd")
        self.assertIsNone(specifics.held(volume, "0.1", other(None)))
        self.assertEqual(specifics.held(rows["LastUsedGPU@0"], "x", same), "game")
        self.assertEqual(specifics.held(device, "x", other("nvidia")), "system")
        self.assertIsNone(specifics.held(device, "x", same))
        self.assertIsNone(specifics.held(reflex, "Disabled", other("nvidia")))
        self.assertEqual(specifics.held(reflex, "Disabled", other("amd")), "system")
        self.assertEqual(specifics.held(reflex, "Disabled", other(None)), "system")
        self.assertIsNone(specifics.held(reflex, "Disabled", same))
        for value, nvidia, amd in (("SMAA", None, None), ("DLSS", None, "system"), ("FSR AA", "system", None),
                                   ("XeSS", "system", "system")):
            self.assertEqual((specifics.held(aa, value, other("nvidia")), specifics.held(aa, value, other("amd"))),
                             (nvidia, amd), value)
        player = dict(aa, key="Example@0")
        with mock.patch.dict(specifics.LISTED, {(SYSTEM, "Example"): dict(
                scope="player", vendors={}, match="", share="", reason="Example")}):
            self.assertEqual(specifics.held(player, "x", other(None)), "player")
            self.assertIsNone(specifics.held(player, "x", dict(specifics.STRANGER, same_player=True)))


class Importing(unittest.TestCase):
    def start(self, data):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        httpd, address = editor.server(data, None, Path(temp.name))
        self.url = urlsplit(address)
        worker = Thread(target=httpd.serve_forever, args=(.02,), daemon=True)
        worker.start()
        self.addCleanup(lambda: (httpd.shutdown(), httpd.server_close(), worker.join(5)))

    def restore(self, stores, status=200):
        conn = http.client.HTTPConnection(self.url.netloc, timeout=15)
        conn.request("POST", self.url.path + "restore", folder_zip(stores),
                     {"Origin": "http://" + self.url.netloc, "Content-Type": "application/zip"})
        response = conn.getresponse()
        body = json.loads(response.read())
        conn.close()
        self.assertEqual(response.status, status, body)
        return body

    def test_other_pc_same_vendor(self):
        self.start(MINE)
        result = self.restore(THEIRS)
        self.assertEqual(changed(result, MINE), {X: "1.75", VOLUME: "0.250000", VRAM: "0.300000", MIC: "3.000000",
                                                 REFLEX: "Disabled"})
        self.assertEqual(result["match"], {"pc": False, "player": False, "vendor": "nvidia"})
        self.assertEqual(result["held"], {"system": ["Speakers/Headphones Game Sound Device", "Upscaling / Sharpening"],
                                          "player": ACCOUNT_FLAGS})
        self.assertEqual(result["protected"], ["DetectedCores", "DetectedMemoryAmountMB", "LastUsedGPU",
                                               "MatchEndShouldRecordDLogInt", "Monitor", "Save timestamp"])
        # Keybinds, the unknown record and the aim assist companion flag, which travels only with an aim assist
        # setting this config lacks.
        self.assertEqual((result["skipped"], result["other"]), ([], 3))
        text = json.dumps(result)
        for foreign in FOREIGN:
            self.assertNotIn(foreign, text)

        # Accepting every difference changes only those records. Everything the game wrote stays.
        out = editor.assemble(MINE, None, dict(edits=changed(result, MINE), copies=[]))[0]
        self.assertEqual({n for n in stage.FILES if out[n] != MINE[n]}, {MAIN, SYSTEM, LOCAL})
        before, after = editor.records(MINE), editor.records(out)
        self.assertEqual({s for s in before if before[s]["raw_le"] != after[s]["raw_le"]},
                         {X, VOLUME, VRAM, MIC, REFLEX})
        self.assertIn(b"ABC123!?", out[MAIN])
        self.assertEqual(after[STAMP]["raw_le"], before[STAMP]["raw_le"])
        self.assertEqual(after[EULA]["value"], True)

    def test_same_player_keeps_account_flags_as_they_are(self):
        rows, theirs = editor.records(MINE), editor.records(THEIRS)
        found = dict(specifics.STRANGER, same_player=True)
        left = presets.kept(rows, theirs, editor.model(THEIRS), found)
        self.assertEqual(left["kept"]["player"], [])
        self.assertLessEqual(set(ACCOUNT_FLAGS), set(left["protected"]))
        self.assertEqual(presets.kept(rows, theirs, editor.model(THEIRS))["kept"]["player"], ACCOUNT_FLAGS)

    def test_tpm_notice_belongs_to_the_pc(self):
        other = config(1, tpm=2)
        rows, theirs = editor.records(MINE), editor.records(other)
        tpm = "seenTpmAttestationPopupVersion (TPM attestation notice seen on this PC)"
        self.assertTrue(specifics.context(rows, theirs)["same_pc"])
        self.assertIn(tpm, presets.kept(rows, theirs, editor.model(other), specifics.context(rows, theirs))["protected"])
        self.assertEqual(presets.kept(rows, theirs, editor.model(other))["kept"]["system"], [tpm])

    def test_other_pc_other_vendor(self):
        self.start(AMD)
        result = self.restore(THEIRS)
        self.assertEqual(changed(result, AMD), {X: "1.75", VOLUME: "0.250000", VRAM: "0.300000", MIC: "3.000000"})
        self.assertEqual(result["held"]["system"], ["NVIDIA Reflex Low Latency", "Speakers/Headphones Game Sound Device",
                                                    "Upscaling / Sharpening"])
        self.assertEqual(result["match"]["vendor"], "amd")
        neutral = config(2, aa=b"SMAA")
        self.assertEqual(changed(self.restore(neutral), AMD)[UPSCALER], "SMAA")

    def test_same_pc_imports_its_own_specifics(self):
        self.start(MINE)
        earlier = config(1, x=1.75, aa=b"XeSS", reflex=b"Disabled", stamp=1700999488, logging=15)
        result = self.restore(earlier)
        self.assertEqual(result["match"], {"pc": True, "player": False, "vendor": "nvidia"})
        self.assertEqual(changed(result, MINE), {X: "1.75", UPSCALER: "XeSS", REFLEX: "Disabled"})
        self.assertEqual(result["held"], {"system": [], "player": []})
        self.assertEqual(result["protected"], ["MatchEndShouldRecordDLogInt", "Save timestamp"])
        # A second device on the same PC is still read-only, so it is listed as kept, not held back.
        moved = config(1, x=1.75)
        moved[SYSTEM] = moved[SYSTEM].replace(b"Monitor@0", b"SoundInputDevice@0;2059;35888 = {0.0.0.00000000}."
                                              b"{00000000-0000-0000-0000-000000000009}\r\nMonitor@0")
        mine = dict(MINE, **{SYSTEM: MINE[SYSTEM].replace(b"Monitor@0", b"SoundInputDevice@0;2059;35888 = \r\n"
                                                                          b"Monitor@0")})
        rows, theirs = editor.records(mine), editor.records(moved)
        found = specifics.context(rows, theirs)
        left = presets.kept(rows, theirs, editor.model(moved), found)
        self.assertTrue(found["same_pc"])
        self.assertEqual((left["protected"], left["kept"]),
                         (["Microphone Input Device"], {"system": [], "player": []}))
        self.assertEqual(presets.kept(rows, theirs, editor.model(moved))["kept"]["system"], ["Microphone Input Device"])

    def test_own_backup_is_a_no_op(self):
        self.start(MINE)
        result = self.restore(MINE)
        self.assertEqual(changed(result, MINE), {})
        self.assertEqual((result["held"], result["protected"], result["skipped"], result["other"]),
                         ({"system": [], "player": []}, [], [], 0))

    def test_missing_and_unknown_keys(self):
        self.start(MINE)
        sparse = config(2, x=1.75, volume=None, extra=b"BrandNewSetting@0;1234;5678 = 5 // 0 to 9\r\n")
        result = self.restore(sparse)
        self.assertNotIn(VOLUME, result["values"])
        self.assertEqual(result["values"][X], "1.75")
        self.assertEqual(result["other"], 1)
        self.assertIn("Monitor", result["protected"])

    def test_other_layout_is_left_alone(self):
        self.start(MINE)
        result = self.restore(drift(THEIRS))
        self.assertNotIn(X, result["values"])
        self.assertEqual((result["values"][VOLUME], result["other"]), ("0.250000", 4))


def drift(stores):
    """The same record under different descriptors, as in another game build."""
    return dict(stores, **{MAIN: stores[MAIN].replace(bytes.fromhex("5cbabb3f019e00"), bytes.fromhex("5cbabb3f019f00"))})


class Preview(unittest.TestCase):
    def test_setting_missing_here_is_skipped_and_named(self):
        older = drift(MINE)
        result = presets.preview(editor.model(older), editor.records(older),
                                 presets.recorded(editor.model(THEIRS), editor.records(THEIRS)), private=True)
        self.assertNotIn(X, result["values"])
        self.assertEqual((result["skipped"], result["values"][VOLUME]), (["Horizontal Stick Sensitivity"], "0.250000"))

    def test_own_presets_are_not_filtered(self):
        model, rows = editor.model(AMD), editor.records(AMD)
        slot = model["controls"][REFLEX]["portable"]["slot"]
        self.assertEqual(presets.preview(model, rows, {slot: "Disabled"})["values"], {REFLEX: "Disabled"})
        held = presets.preview(model, rows, {slot: "Disabled"}, private=True, found=specifics.STRANGER)
        self.assertEqual((held["values"], held["held"]["system"]), ({}, ["NVIDIA Reflex Low Latency"]))

    def test_game_written_slots_never_enter_values(self):
        self.assertFalse(any(s[2].startswith(("LastUsedGPU@", "Monitor@")) and info["slot"] in
                             presets.recorded(editor.model(THEIRS), editor.records(THEIRS))
                             for s, info in presets.SLOTS.items()))


def unzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return {n: z.read(n) for n in z.namelist()}


class Sharing(unittest.TestCase):
    def test_share_strips_identity_and_keeps_settings(self):
        mine = config(1, changed_aim=True, offline=True)
        original = copy.deepcopy(mine)
        raw = live.shared_zip(mine)
        self.assertEqual(mine, original)
        files = unzip(raw)
        self.assertEqual(set(files), {"players/" + SYSTEM} | {"players/0/" + n for n in live.ACCOUNT_FILES})
        blob = b"".join(files.values())
        for secret in (b"Example NVIDIA GPU", b"Example Monitor", b"00000000001}", struct.pack("<I", 1700000064)):
            self.assertNotIn(secret, blob)
        account, stores = live.read_players_zip(raw)
        self.assertEqual(account, live.SHARED)
        before, after = editor.records(mine), editor.records(stores)
        self.assertEqual(set(before), set(after))
        gone = {s for s in before if before[s]["raw_le"] != after[s]["raw_le"]}
        self.assertEqual({after[s]["key"]: after[s]["value"] for s in gone},
                         {"SoundOutputDevice@0": "", "Monitor@0": "", "LastUsedGPU@0": "",
                          "DetectedMemoryAmountMB@0": "0", "DetectedCores@0": "0", "685978DB@0": 0,
                          "4772421C@0": 0, "B2153D95@1": False, "1393DA89@0": False, "18C252B8@0": -1,
                          "09677993@0": False})
        companion = MAIN + "/1/E2482BDC@0/bool"
        self.assertTrue(all(after[s]["raw_le"] == before[s]["raw_le"]
                            for s in (X, VOLUME, VRAM, MIC, REFLEX, companion)))
        self.assertEqual(after[companion]["value"], True)
        self.assertEqual(stores[stage.EXTRA[-1]], mine[stage.EXTRA[-1]])

    def test_placeholders_keep_types(self):
        stripped = specifics.strip({**MINE, SYSTEM: MINE[SYSTEM] + b"DetectedFrequencyGHz@0;21498;7764 = 3.125000"
                                    b" // -1.000000 to 1.000000\r\nGPUName@0;2059;35888 = Example GPU\r\n"})
        rows = {r["key"]: r for r in stage.parse_store(SYSTEM, stripped[SYSTEM])[0]}
        self.assertEqual((rows["DetectedFrequencyGHz@0"]["value"], rows["DetectedFrequencyGHz@0"]["text_type"]),
                         ("0.000000", "f32"))
        self.assertEqual((rows["GPUName@0"]["value"], rows["GPUName@0"]["text_type"]), ("", "text"))
        self.assertEqual(specifics.strip(example()), example())

    def test_shared_zip_imports_cleanly_elsewhere(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        httpd, address = editor.server(AMD, None, Path(temp.name))
        url = urlsplit(address)
        worker = Thread(target=httpd.serve_forever, args=(.02,), daemon=True)
        worker.start()
        self.addCleanup(lambda: (httpd.shutdown(), httpd.server_close(), worker.join(5)))
        conn = http.client.HTTPConnection(url.netloc, timeout=15)
        conn.request("POST", url.path + "restore", live.shared_zip(THEIRS),
                     {"Origin": "http://" + url.netloc, "Content-Type": "application/zip"})
        response = conn.getresponse()
        result = json.loads(response.read())
        conn.close()
        self.assertEqual(response.status, 200, result)
        self.assertEqual(result["match"], {"pc": False, "player": False, "vendor": "amd"})
        self.assertEqual(changed(result, AMD), {X: "1.75", VOLUME: "0.250000", VRAM: "0.300000", MIC: "3.000000"})


@unittest.skipUnless(os.environ.get("COD26_PACK"), "requires a private input")
class PrivatePack(unittest.TestCase):
    def test_every_listed_name_exists(self):
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        model = editor.model(data)
        found = {(c["file"], c["key"].rsplit("@", 1)[0]) for c in model["controls"].values() if c.get("local")}
        prefixes = {(f, n) for (f, n) in specifics.LISTED if n.endswith("*")}
        names = found | {(c["file"], c["name"]) for c in model["controls"].values() if c.get("local")}
        self.assertEqual(set(specifics.LISTED) - names - prefixes, set())
        self.assertTrue(all(any(n.startswith(p[:-1]) for f, n in names if f == file) for file, p in prefixes))
        self.assertFalse(any(c.get("local") in ("game", "player") for c in model["controls"].values()
                             if "portable" in c or c["access"] != "READ ONLY"))
        # Flags the game sets when a setting changes are never held back.
        self.assertFalse(any(c.get("local") for c in model["controls"].values() if c["name"] in specifics.COMPANIONS))

    def test_share_of_real_stores_verifies(self):
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        stores = live.read_players_zip(live.shared_zip(data))[1]
        before, after = editor.records(data), editor.records(stores)
        self.assertEqual(before.keys(), after.keys())
        for sid, row in after.items():
            listed = specifics.entry(row)
            if not (listed and listed["share"]):
                self.assertEqual(row["raw_le"], before[sid]["raw_le"], sid)
            elif row["file"] == SYSTEM:
                self.assertIn(row["value"], ("", "0", "0.000000"), sid)


if __name__ == "__main__":
    unittest.main()
