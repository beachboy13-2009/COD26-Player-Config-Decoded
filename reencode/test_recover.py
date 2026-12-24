"""Copied-store recovery checks. No real profile bytes or private paths are embedded."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

from recover import compare, plan, selector
from stage import (FILES, PROFILES, TEXTS, identity, inspect, parse_store, read_snapshot,
                   stage, write_bundle)
from test_stage import example, frame, item, find, alternate

MAIN, PM = PROFILES[:2]
SYSTEM = TEXTS[-1]
CAMERA = MAIN + "/1/09853B86@0/f32"
STICK = MAIN + "/1/3FBBBA5C@1/f32"
TIMING = MAIN + "/1/B47BE3AB@1/string"
VOLUME = SYSTEM + "/0/Volume@0/f32"
HERE = Path(__file__).resolve().parent


def run(*args, success=True):
    result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=HERE,
                            capture_output=True, text=True)
    if (result.returncode == 0) != success:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout


def write_source(path, data):
    with zipfile.ZipFile(path, "x") as z:
        for name, raw in data.items():
            z.writestr(name, raw)


class Selection(unittest.TestCase):
    def setUp(self):
        self.a = example()
        self.b = example()
        self.b[MAIN] = self.b[MAIN].replace(b"ABC123!?", b"12345678")
        self.b[MAIN] = self.b[MAIN].replace(struct.pack("<f", 2.5), struct.pack("<f", 1.1))
        self.b[SYSTEM] = self.b[SYSTEM].replace(b"0.500000", b"0.250000").replace(b"false", b"true")

    def test_only_picks(self):
        self.assertEqual(set(compare(self.a, self.b)[2]), {STICK, VOLUME})
        sheet, data, report = plan(self.a, self.b, [STICK])
        self.assertEqual(len(report["changes"]), 1)
        self.assertEqual(data[MAIN], self.b[MAIN].replace(b"12345678", b"ABC123!?"))
        self.assertEqual([n for n in FILES if data[n] != self.a[n]], [MAIN])
        self.assertEqual(stage(self.a, sheet)[0], data)
        self.assertEqual(plan(data, self.a, [STICK])[1], self.a)
        self.assertEqual(plan(self.a, self.b, [VOLUME])[1][SYSTEM],
                         self.a[SYSTEM].replace(b"0.500000", b"0.250000"))

    def test_resize_and_boolean(self):
        self.a[SYSTEM] += b"ShowFPSCounter@0;57752;48403 = true\r\n"
        self.b[SYSTEM] += b"ShowFPSCounter@0;57752;48403 = false\r\n"
        fps = SYSTEM + "/0/ShowFPSCounter@0/bool"
        donor = inspect(self.b)
        find(donor, MAIN, "B47BE3AB@1")["new"] = "interpolated"
        self.b = stage(self.b, donor)[0]
        sheet, out, _ = plan(self.a, self.b, [STICK, TIMING, fps])
        self.assertIs(find(sheet, SYSTEM, "ShowFPSCounter@0")["new"], False)
        self.assertIn(b"interpolated", out[MAIN])
        self.assertEqual(out[PM], self.a[PM])
        self.assertEqual(plan(out, self.a, [STICK, TIMING, fps])[1], self.a)

    def test_wrong_store_and_schema(self):
        blocked = [[], [STICK, STICK], [STICK.replace(MAIN, PM)], [TIMING],
                   [STICK.replace("/1/", "/2/")], ["3FBBBA5C@1"],
                   [STICK, SYSTEM + "/0/ConfigCloudStorageEnabled@0/bool"]]
        for picks in blocked:
            with self.subTest(picks=picks), self.assertRaises(ValueError):
                plan(self.a, self.b, picks)
        self.b[MAIN] = frame(item(0x3FBBBA5C, 8, struct.pack("<f", 2.0), 159, 50711))
        self.assertNotIn(STICK, compare(self.a, self.b)[2])
        with self.assertRaises(ValueError):
            plan(self.a, self.b, [STICK])

    def test_bounds_and_lossy_text(self):
        self.b[MAIN] = self.b[MAIN].replace(struct.pack("<f", 1.1), struct.pack("<f", 6.0))
        self.b[SYSTEM] = self.b[SYSTEM].replace(b"0.250000", b"0.25")
        _, _, choices, rejected, _ = compare(self.a, self.b)
        self.assertFalse(choices)
        self.assertEqual(rejected, {STICK, VOLUME})
        with self.assertRaises(ValueError):
            plan(self.a, self.b, [VOLUME])

    def test_cli_and_wrong_plan(self):
        with TemporaryDirectory() as tmp:
            a, b, out, sheet = [Path(tmp)/name for name in ("a.zip", "b.zip", "out.zip", "sheet.json")]
            write_source(a, self.a)
            write_source(b, self.b)
            self.assertIn(STICK, run("recover.py", "list", a, b))
            run("recover.py", "sheet", a, b, sheet, "--take", STICK)
            run("recover.py", "sheet", a, b, sheet, "--take", STICK, success=False)
            run("stage.py", "build", a, sheet, out)
            run("stage.py", "verify", a, sheet, out)
            run("recover.py", "verify", a, b, sheet, out, "--take", STICK)
            run("recover.py", "verify", a, b, sheet, out, "--take", VOLUME, success=False)
            original = sheet.read_bytes()
            changed = json.loads(original)
            find(changed, MAIN, "3FBBBA5C@1")["new"] = 1.75
            sheet.write_text(json.dumps(changed))
            run("recover.py", "verify", a, b, sheet, out, "--take", STICK, success=False)
            sheet.write_bytes(original)
            with zipfile.ZipFile(out, "a") as z:
                z.writestr("unexpected", b"extra")
            run("recover.py", "verify", a, b, sheet, out, "--take", STICK, success=False)
            self.assertEqual(read_snapshot(a)[1], self.a)
            self.assertEqual(read_snapshot(b)[1], self.b)


@unittest.skipUnless(os.environ.get("COD26_PACK"), "set COD26_PACK to a private research ZIP")
class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pack = Path(os.environ["COD26_PACK"])
        cls.current = read_snapshot(pack, "Live")[1]
        cls.earlier = read_snapshot(pack, "Dec12")[1]

    def test_both_directions(self):
        from reference import export
        from validate_export import validate
        for base, donor in ((self.current, self.earlier), (self.earlier, self.current)):
            picks = list(compare(base, donor)[2])
            self.assertEqual(len(picks), 9)
            self.assertIn(CAMERA, picks)
            _, mixed, audit = plan(base, donor, picks)
            self.assertEqual({n for n in FILES if mixed[n] != base[n]}, {MAIN, SYSTEM})
            self.assertEqual(len(audit["changes"]), 9)
            # Check all named and unnamed payloads, including excluded differences.
            kept = 0
            for name in PROFILES + TEXTS:
                old, other, new = [parse_store(name, src[name])[0] for src in (base, donor, mixed)]
                self.assertEqual(len(old), len(new))
                self.assertEqual(len(old), len(other))
                for x, y, z in zip(old, other, new):
                    self.assertEqual(identity(x), identity(y))
                    self.assertEqual(identity(x), identity(z))
                    chosen = selector(identity(x)) in picks
                    self.assertEqual(z["raw_le"], (y if chosen else x)["raw_le"])
                    kept += int(not chosen and x["raw_le"] != y["raw_le"])
            self.assertEqual(kept, 9)
            self.assertEqual(plan(mixed, base, picks)[1], base)
            with TemporaryDirectory() as tmp:
                bundle, decoded = Path(tmp)/"trial.zip", Path(tmp)/"decoded"
                write_bundle(bundle, mixed, audit)
                export(bundle, decoded)
                self.assertEqual(validate(bundle, decoded)[0], 12)

    def test_camera_isolation(self):
        _, out, _ = plan(self.current, self.earlier, [CAMERA])
        self.assertEqual([n for n in FILES if self.current[n] != out[n]], [MAIN])
        rows = parse_store(MAIN, self.current[MAIN])[0]
        pos = next(r["offset"] for r in rows if selector(identity(r)) == CAMERA)
        a, b = self.current[MAIN], self.earlier[MAIN]
        self.assertEqual(out[MAIN], a[:pos] + b[pos:pos+4] + a[pos+4:])

    def test_synthetic_donor_all_reviewed_types(self):
        sheet = inspect(self.current)
        for e in sheet["controls"]:
            e["new"] = alternate(e)
        donor, _ = stage(self.current, sheet)
        picks = list(compare(self.current, donor)[2])
        self.assertEqual(len(picks), len(sheet["controls"]))
        self.assertEqual(plan(self.current, donor, picks)[1], donor)
        self.assertEqual(plan(donor, self.current, picks)[1], self.current)
