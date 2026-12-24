"""Test reviewed UI declarations, sheet compatibility and donor-only transfers."""
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import stage
from catalog import validate_binary
from recover import plan, selector
from test_recover import run, write_source
from test_stage import example, frame, item
from transfer import differences, profiles, transfer


def generated(alternate):
    result = example()
    for file in stage.PROFILES:
        records = [item(0x123, 11, b"opaque!!")]
        for (name, section, key, kind), rule in stage.DONOR_RULES.items():
            if file != name:
                continue
            uid, suffix = key.split("@")
            value = {"string": ("short", "longer_test_fixture"), "i32": (2, 3), "f32": (1.0, 1.5)}
            tag = {"string": 9, "i32": 6, "f32": 8}[kind]
            payload = stage.payload({"kind": kind}, value[kind][alternate])
            records.append(item(int(uid, 16), tag, payload, int(rule["A"]), int(rule["B"]), int(suffix)))
        result[file] = frame(*records) + frame()
    return result


class Expansion(unittest.TestCase):
    def test_partitions(self):
        self.assertEqual(Counter(r["basis"] for r in stage.RULES.values()),
                         {"native": 199, "type": 23, "peer": 38, "trial": 13, "registry_bool": 194, "observed": 40})
        self.assertEqual(Counter(k[3] for k in stage.DONOR_RULES), {"string": 58, "i32": 48, "f32": 33})
        self.assertFalse(stage.RULES.keys() & stage.DONOR_RULES.keys())
        for key in list(stage.RULES) + list(stage.DONOR_RULES):
            self.assertNotIn(key[2].split("@")[0], {"ConfigCloudStorageEnabled", "9222ED32", "62DA0D11",
                                                     "20945217", "96645C63", "FDEB806F", "F01DD007"})

    def test_registry_drift(self):
        key = (stage.PROFILES[0], 1, "4C517513@1", "bool")
        rule = stage.EXTRA_RULES[key]
        for change in [dict(tokens="0000000000000000"), dict(label="unreviewed"), dict(domain="0 to 1")]:
            with self.assertRaises(ValueError):
                validate_binary(key, dict(rule, **change))

    def test_new_sheet_and_old_sheet(self):
        base = example()
        binary = stage.PROFILES[0]
        base[binary] = frame(item(0x4C517513, 1, bytes(1), 17649, 48403))
        old = stage.inspect(base, stage.LEGACY)
        fresh = stage.inspect(base)
        self.assertEqual(len(fresh["controls"]), len(old["controls"]) + 1)
        self.assertEqual(stage.stage(base, old)[0], base)
        switch = next(c for c in fresh["controls"] if c["key"] == "4C517513@1")
        switch["new"] = True
        updated = stage.stage(base, fresh)[0]
        self.assertEqual(updated[binary], frame(item(0x4C517513, 1, bytes([1]), 17649, 48403)))
        with self.assertRaises(ValueError):
            stage.stage(base, dict(fresh, format=stage.LEGACY))
        base[binary] = frame(item(0x4C517513, 1, bytes(1), 17649, 48404))
        self.assertFalse(any(e["key"] == "4C517513@1" for e in stage.inspect(base)["controls"]))

    def test_native_hint_drift(self):
        src = example()
        name = stage.TEXTS[-1]
        src[name] += b"MaxFpsInMenu@0;" + ("{A};{B}".format(**stage.EXTRA_RULES[
            (name, 0, "MaxFpsInMenu@0", "i32")])).encode() + b" = 60 // 30 to 300\r\n"
        sheet = stage.inspect(src)
        target = next(e for e in sheet["controls"] if e["key"] == "MaxFpsInMenu@0")
        for invalid in (29, 301, 60.5, False):
            target["new"] = invalid
            with self.assertRaises(ValueError):
                stage.stage(src, sheet)
        target["new"] = 90
        self.assertIn(b" = 90 // 30 to 300", stage.stage(src, sheet)[0][name])
        src[name] = src[name].replace(b"30 to 300", b"30 to 240")
        self.assertFalse(any(e["key"] == "MaxFpsInMenu@0" for e in stage.inspect(src)["controls"]))

    def test_all_donor_signatures(self):
        a, b = generated(0), generated(1)
        picks = list(differences(a, b))
        self.assertEqual(len(picks), 139)
        out, audit = transfer(a, b, picks)
        self.assertEqual(out, b)
        self.assertEqual(audit["selections"], sorted(picks))
        self.assertEqual(transfer(out, a, picks)[0], a)
        keys = {(e["file"], e["section"], e["key"], e["kind"]) for e in stage.inspect(a)["controls"]}
        self.assertFalse(keys & stage.DONOR_RULES.keys())
        with self.assertRaises(ValueError):
            plan(a, b, picks[:1])
        for wrong in ([], [picks[0], picks[0]], [picks[0], "unknown"], [picks[0].replace("/1/", "/2/")]):
            with self.assertRaises(ValueError):
                transfer(a, b, wrong)
        with self.assertRaises(ValueError):
            transfer(a, a, picks[:1])

    def test_donor_validation(self):
        a, b = generated(0), generated(1)
        key = next(k for k in stage.DONOR_RULES if k[3] == "string")
        pick = selector(key)
        row = profiles(b)[pick]
        pos = row["record_offset"]
        for offset in (5, 7, 11):
            changed = bytearray(b[key[0]])
            changed[pos+offset] = (changed[pos+offset] ^ 1) if offset != 11 else 0
            with self.assertRaises(ValueError):
                transfer(a, {**b, key[0]: bytes(changed)}, [pick])

    def test_profile_only_cli(self):
        a, b = generated(0), generated(1)
        pick = next(iter(differences(a, b)))
        with TemporaryDirectory() as tmp:
            base, donor, out = [Path(tmp)/n for n in ("a.zip", "b.zip", "out.zip")]
            write_source(base, a)
            write_source(donor, {n: b[n] for n in stage.PROFILES})
            self.assertIn(pick, run("transfer.py", "list", base, donor))
            run("transfer.py", "build", base, donor, out, "--take", pick)
            run("transfer.py", "verify", base, donor, out, "--take", pick)
            run("transfer.py", "build", base, donor, out, "--take", pick, success=False)
            run("transfer.py", "verify", base, donor, out, "--take", "unknown", success=False)
            with self.assertRaises(ValueError):
                stage.read_snapshot(donor)
            split = Path(tmp)/"split.zip"
            write_source(split, {str(i)+"/"+n: b[n] for i, n in enumerate(stage.PROFILES)})
            with self.assertRaises(ValueError):
                stage.read_snapshot(split, profiles_only=True)


@unittest.skipUnless(os.environ.get("COD26_PACK"), "set COD26_PACK to a private research ZIP")
class ArchiveExpansion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(os.environ["COD26_PACK"])
        cls.current = stage.read_snapshot(source, "Live")[1]
        cls.previous = stage.read_snapshot(source, "Dec12")[1]
        cls.october = stage.read_snapshot(source, "Oct", profiles_only=True)[1]

    def test_original_sheets(self):
        for data in (self.current, self.previous):
            self.assertEqual(len(stage.inspect(data)["controls"]), 507)
            self.assertEqual(len(stage.inspect(data, stage.LEGACY)["controls"]), 166)
            self.assertEqual(len(profiles(data)), 139)
        key = "g.cod26.1.0.b/1/09853B86@0/f32"
        a = plan(self.current, self.previous, [key], stage.LEGACY)
        b = plan(self.current, self.previous, [key])
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[2]["format"], stage.LEGACY)

    def test_october_transfer(self):
        from reference import export
        from validate_export import validate
        self.assertEqual(len(profiles(self.october)), 139)
        picks = list(differences(self.current, self.october))
        self.assertEqual(len(picks), 13)
        for pick in picks:
            out, _ = transfer(self.current, self.october, [pick])
            self.assertEqual(list(differences(self.current, out)), [pick])
        merged, report = transfer(self.current, self.october, picks)
        self.assertEqual([n for n in stage.FILES if merged[n] != self.current[n]], list(stage.PROFILES[:2]))
        self.assertEqual(transfer(merged, self.current, picks)[0], self.current)
        with TemporaryDirectory() as tmp:
            bundle, folder = Path(tmp)/"test.zip", Path(tmp)/"decoded"
            stage.write_bundle(bundle, merged, report)
            export(bundle, folder)
            self.assertEqual(validate(bundle, folder)[0], 12)
