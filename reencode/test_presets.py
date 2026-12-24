"""Offline portable setting tests. The HTTP checks use a disposable session."""
import http.client
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.parse import urlsplit
import zipfile

import live
import menu_editor as editor
import presets
import stage
from test_stage import alternate, example
from test_expansion import generated
from test_menu_editor import X


def folder_zip(stores, account="1234567", root="players/"):
    """A whole players folder as the importer expects it, built from twelve stores."""
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        z.writestr(root + live.SYSTEM, stores[live.SYSTEM])
        z.writestr(root + "s.1.0.cod25.txt", b"older title\r\n")
        for name in live.ACCOUNT_FILES:
            z.writestr(root + account + "/" + name, stores[name])
    return stream.getvalue()


class Files(unittest.TestCase):
    def setUp(self):
        self.src = example()
        self.model = editor.model(self.src)
        self.rows = editor.records(self.src)
        self.slot = self.model["controls"][X]["portable"]["slot"]

    def test_recorded_values_preview(self):
        out = editor.assemble(self.src, None, dict(edits={X: "1.75"}, copies=[]))[0]
        values = presets.recorded(editor.model(out), editor.records(out))
        self.assertEqual(values[self.slot], "1.75")
        preview = presets.preview(self.model, self.rows, values, private=True)
        self.assertEqual({k: v for k, v in preview["values"].items() if v != self.model["controls"][k]["current"]},
                         {X: "1.75"})
        self.assertEqual(self.src, example())

    def test_reject_malformed_and_scope_drift(self):
        for invalid in ["5", "-1", "NaN", "", True, {}, ["1"], 2, "999e9"]:
            with self.assertRaises(ValueError):
                presets.preview(self.model, self.rows, {self.slot:invalid})
        src = self.src.copy()
        main = stage.PROFILES[0]
        src[main] = src[main].replace(bytes.fromhex("5cbabb3f019e00"), bytes.fromhex("5cbabb3f019f00"))
        with self.assertRaises(ValueError):
            presets.preview(editor.model(src),editor.records(src),{self.slot:"1.75"})

    def test_http_zip_session(self):
        with TemporaryDirectory() as root:
            server, address = editor.server(self.src, None, Path(root))
            url = urlsplit(address)
            worker = Thread(target=server.serve_forever, args=(.02,), daemon=True)
            worker.start()

            def post(route, body, status=200, origin="http://" + url.netloc):
                conn = http.client.HTTPConnection(url.netloc, timeout=15)
                binary = isinstance(body, bytes)
                conn.request("POST", url.path + route, body if binary else json.dumps(body),
                             {"Origin":origin, "Content-Type":"application/zip" if binary else "application/json"})
                response = conn.getresponse()
                raw = response.read()
                self.assertEqual(response.status, status, raw[:150])
                self.assertEqual(response.getheader("Cache-Control"), "no-store")
                conn.close()
                return raw if not raw or response.getheader("Content-Type") == "application/zip" else json.loads(raw)

            try:
                post("backup", {"name": "x"}, 403, "null")
                post("restore", b"bad", 400)
                post("download", {"trial":"../"},400)
                post("preview", "{}", 403)
                for route, body in (("backup", {"name": "x"}), ("share", {"changes": None}), ("archives", {}),
                                    ("reveal", {"archive": "x"})):
                    self.assertIn("live settings", post(route, body, 400)["error"])
                self.assertIn("account folder", post("restore", presets.backup(self.src), 400)["error"])
                self.assertEqual(post("restore", folder_zip(self.src))["values"][X], "2.5")
                self.assertFalse(list(Path(root).iterdir()))
                for request in (dict(original=True), dict(edits={X: "1.75"}, copies=[])):
                    trial = post("build", request)["trial"]
                    download = post("download", dict(trial=trial))
                    staged = presets.read_backup(download)
                    self.assertEqual(staged, editor.assemble(self.src,None,request)[0])
                    self.assertEqual(post("restore", folder_zip(staged))["values"][X],
                                     "2.5" if "original" in request else "1.75")
                    (Path(root)/trial/"staged.zip").write_bytes(b"damaged")
                    post("download", dict(trial=trial),400)
            finally:
                server.shutdown()
                server.server_close()
                worker.join()

    def test_compatible_choice_records_not_freeform(self):
        base, other = generated(0), generated(1)
        target = editor.model(base)
        incoming = presets.recorded(editor.model(other), editor.records(other))
        rows = editor.records(base)
        result = presets.preview(target, rows, incoming)
        self.assertEqual(len(result["choices"]), 49)
        plan = dict(edits={},copies=[],choices=result["choices"])
        actual, audit = editor.assemble(base,None,plan)
        expected, _ = editor.transfer(base,other,list(result["choices"]))
        self.assertEqual(actual,expected)
        self.assertEqual(len(audit["changes"]),49)
        one, two = list(result["choices"])[:2]
        slot = target["controls"][one]["portable"]["slot"]
        original = result["choices"][one]["choice"]
        for bad in ("freeform", {"choice":"abcd"}, result["choices"][two],
                    {"choice":original+original}, {"choice":"00"*4+original[8:]}):
            with self.assertRaises(ValueError):
                presets.preview(target,rows,{slot:bad})
        for bad in [dict(plan, copies=[one]),dict(plan,edits={one:"x"}),
                    dict(plan,choices={one:result["choices"][two]}),
                    dict(plan,choices={one:"freeform"})]:
            with self.assertRaises(ValueError):
                editor.assemble(base,None,bad)

    @unittest.skipUnless(os.environ.get("COD26_PACK"), "requires a private input")
    def test_all_portable_settings(self):
        data = stage.read_snapshot(Path(os.environ["COD26_PACK"]), "Live")[1]
        model = editor.model(data)
        allowed = presets.slots(model)
        edits = {}
        for e in stage.inspect(data)["controls"]:
            sid = editor.key(e)
            if model["controls"][sid].get("portable"):
                edits[sid] = str(alternate(e)).lower() if e["kind"] == "bool" else str(alternate(e))
        self.assertGreaterEqual(len(edits),219)
        self.assertTrue(all(c["access"] in ("EDIT","COPY ONLY") and c.get("local") != "game"
                            for _, c in allowed.values()))
        self.assertGreaterEqual(sum(c.get("vendor") is not None for _, c in allowed.values()),4)
        rows = editor.records(data)
        out, report = editor.assemble(data,None,dict(edits=edits,copies=[]))
        self.assertEqual(len(report["changes"]), len(edits))
        self.assertEqual(presets.read_backup(presets.backup(out)),out)
        values = presets.recorded(editor.model(out), editor.records(out))
        accepted = presets.preview(model, rows, values)
        self.assertNotIn("choices",accepted)
        self.assertLessEqual(edits.keys(), accepted["values"].keys())
        # Floats come back in their stored spelling, for example 0 or 0.000000 for 0.0.
        self.assertEqual([k for k,v in edits.items() if (float(accepted["values"][k]) != float(v)
                          if model["controls"][k]["kind"] == "f32" else accepted["values"][k] != v)], [])

        # Replay a mixed config on an older binary layout without passing the donor ZIP.
        older = dict(data, **stage.read_snapshot(Path(os.environ["COD26_PACK"]),"Oct",profiles_only=True)[1])
        target, before = editor.model(older), editor.records(older)
        result = presets.preview(target, before, presets.recorded(model, rows))
        direct = {sid:v for sid,v in result["values"].items() if sid in edits
                  and v != target["controls"][sid]["current"]}
        self.assertGreater(len(result["choices"]), 0)
        with TemporaryDirectory() as root:
            trial = editor.build(older,None,dict(edits=direct,copies=[],choices=result["choices"]),root)
            dest = Path(root)/trial["trial"]
            editor.verify(older,None,dest)
            after = editor.records(stage.read_snapshot(dest/"staged.zip")[1])
            for sid in result["choices"]:
                self.assertEqual(after[sid]["raw_le"], rows[sid]["raw_le"])
