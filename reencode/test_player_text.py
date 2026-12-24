"""Offline text editor tests. No player data embedded."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from player_text import compile_views, init, render, source, trial, view
from stage import FILES, PROFILES, TEXTS, read_snapshot
from test_recover import run, write_source
from test_stage import alternate, example


class TextWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / "base.zip"
        self.work = self.root / "work"
        self.output = self.root / "trial"
        self.data = example()
        write_source(self.base, self.data)
        with redirect_stdout(StringIO()):
            init(self.base, self.work)
        self.main = self.work / "player.26" / view(PROFILES[0])

    def test_edit_and_verify_cli(self):
        before = self.base.read_bytes()
        text = self.main.read_text(encoding="utf-8")
        self.main.write_bytes(("\ufeff" + text.replace(" = delayed", " = interpolated", 1)
                               .replace("\n", "\r\n")).encode())
        native = self.work / "player.26" / view(TEXTS[-1])
        native.write_text(native.read_text(encoding="utf-8").replace("0.500000", "0.250000"), encoding="utf-8")
        run("player_text.py", "build", self.work, self.output)
        run("player_text.py", "verify", self.work, self.output)
        out = read_snapshot(self.output/"staged.zip")[1]
        self.assertEqual({n for n in FILES if out[n] != self.data[n]}, {PROFILES[0], TEXTS[-1]})
        self.assertIn(b"interpolated", out[PROFILES[0]])
        self.assertEqual(out[TEXTS[-1]], self.data[TEXTS[-1]].replace(b"0.500000", b"0.250000"))
        self.assertEqual(before, self.base.read_bytes())
        self.main.write_text(text, encoding="utf-8")
        with self.assertRaises(ValueError):
            trial(self.work, self.output, False)

    def test_reject_drift_and_invalid_values(self):
        original = self.main.read_text(encoding="utf-8")
        for bad in [original + "added\n", original.replace("00000123@", "00000124@"),
                    original.replace(" = 2.5", " = 300"), original.replace(" = 2.5", " = nan"),
                    original.replace(" = delayed", " = other", 1), original.replace(" = delayed", " = ", 1),
                    original.replace(" = 2.5", " = "),
                    original.replace("0x414243313233213f", "0x414243313233213e"),
                    original.replace("section 1", "section 2")]:
            self.assertNotEqual(bad, original)
            self.main.write_text(bad, encoding="utf-8")
            with self.assertRaises(ValueError):
                trial(self.work, self.output, True)
            self.assertFalse(self.output.exists())
        self.main.write_text(original, encoding="utf-8")
        native = self.work / "player.26" / view(TEXTS[-1])
        text = native.read_text(encoding="utf-8")
        for bad in (text.replace("false", "true"), text.replace("0.500000", "")):
            native.write_text(bad, encoding="utf-8")
            with self.assertRaises(ValueError):
                compile_views(self.work)

    def test_frozen_and_exclusive(self):
        with self.assertRaises(FileExistsError):
            init(self.base, self.work)
        with self.assertRaises(FileExistsError):
            trial(self.work, self.work/"control", True)
        with self.assertRaises(ValueError):
            trial(self.work, self.work/"player.26"/"out", True)
        bad = dict(self.data)
        bad[PROFILES[0]] = bad[PROFILES[0]].replace(b"ABC123!?", b"12345678")
        write_source(self.root/"changed.zip", bad)
        (self.root/"changed.zip").replace(self.work/"baseline.zip")
        with self.assertRaises(ValueError):
            compile_views(self.work)
        write_source(self.root/"extra.zip", {**self.data, "extra.txt": b"x"})
        with self.assertRaises(ValueError):
            source(self.root/"extra.zip")

    def test_added_file(self):
        (self.work/"player.26"/"other.txt").write_text("extra")
        with self.assertRaises(ValueError):
            compile_views(self.work)


@unittest.skipUnless(os.environ.get("COD26_PACK"), "requires the private archive")
class ArchiveWorkflow(unittest.TestCase):
    def test_direct_views_and_readback(self):
        data = read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root/"work"
            write_source(root/"copy.zip", data)
            with redirect_stdout(StringIO()):
                init(root/"copy.zip", work)
            original, slots, sheet = render(data)
            self.assertEqual(len(sheet["controls"]), 507)
            self.assertEqual(sum(e["file"] in PROFILES for e in sheet["controls"]), 307)
            out = read_snapshot(work/"control"/"staged.zip")[1]
            self.assertEqual(out, data)
            for (p, i), (prefix, suffix, e, _) in slots.items():
                v = alternate(e)
                original[p][i] = prefix + (str(v).lower() if isinstance(v, bool) else str(v)) + suffix
            for p, lines in original.items():
                (work/"player.26"/p).write_bytes(("\r\n".join(lines)+"\r\n").encode())
            report = trial(work, root/"all", True)
            self.assertEqual(len(report["changes"]), 507)
            trial(work, root/"all", False)
            main = work/"player.26"/view(PROFILES[0])
            lines = main.read_text(encoding="utf-8").splitlines()
            idx = next(i for i, line in enumerate(lines) if line.startswith("// COPY ONLY"))
            lines[idx + 1] += "x"
            main.write_text("\n".join(lines)+"\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                compile_views(work)

    def test_single_boolean_change(self):
        data = read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root/"work"
            write_source(root/"copy.zip", data)
            run("player_text.py", "init", root/"copy.zip", work)
            main = work/"player.26"/view(PROFILES[0])
            lines = main.read_text(encoding="utf-8").splitlines()
            idx = next(i for i, line in enumerate(lines) if line.startswith("DisplayTelemetryInputLatency@"))
            lhs, old = lines[idx].split(" = ")
            self.assertIn(old, ("true","false"))
            lines[idx] = lhs + " = " + ("true" if old == "false" else "false")
            main.write_text("\n".join(lines)+"\n", encoding="utf-8")
            run("player_text.py", "build", work, root/"one")
            run("player_text.py", "verify", work, root/"one")
            after = read_snapshot(root/"one"/"staged.zip")[1]
            self.assertEqual([n for n in FILES if data[n] != after[n]], [PROFILES[0]])
            a, b = (d[PROFILES[0]] for d in (data, after))
            self.assertEqual(len(a), len(b))
            self.assertEqual(sum(x != y for x,y in zip(a,b)), 1)
