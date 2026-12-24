from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from menu_editor import assemble
from menu_evidence import isolate, check_captures
from test_menu_editor import X, request
from test_stage import example


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.src = example()
        self.alt, _ = assemble(self.src, None, request(X, "1.75"))

    def test_single_return_and_noise(self):
        base = self.src
        proof = isolate("S004", base, base, self.alt, base)
        self.assertEqual(proof["key"], "3FBBBA5C@1")
        self.assertFalse(proof["access_changed"])
        self.assertNotIn("value", proof)
        noisy = dict(self.alt)
        noisy["keybinds.cod26.kb"] += bytes(1)
        second, _ = assemble(self.alt, None, request("s.1.0.cod26.txt/0/Volume@0/f32", "0.6"))
        comments = dict(self.alt)
        name = "s.1.0.cod26.txt"
        comments[name] = comments[name].replace(b"// note", b"// edit")
        for target, control, alternate, restored in [
                ("S005", base, self.alt, base), ("S004", self.alt, self.alt, base),
                ("S004", base, self.alt, self.alt), ("S004", base, noisy, base),
                ("S004", base, base, base), ("S004", base, second, base),
                ("S004", base, comments, base), ("S178", base, self.alt, base)]:
            with self.assertRaises(ValueError):
                isolate(target, base, control, alternate, restored)

    def test_original_members_and_distinct_files(self):
        with TemporaryDirectory() as root:
            paths = [Path(root) / f"fixture-{n}.zip" for n in range(4)]
            for path, data in zip(paths, [self.src, self.src, self.alt, self.src]):
                with zipfile.ZipFile(path, "x") as z:
                    for k, v in data.items():
                        z.writestr(k, v)
            self.assertEqual(check_captures("S004", paths)["stores"], 12)
            with self.assertRaises(ValueError):
                check_captures("S004", [*paths[:3], paths[0]])
            with zipfile.ZipFile(paths[2], "a") as z:
                z.writestr("audit.json", "{}")
            with self.assertRaises(ValueError):
                check_captures("S004", paths)
