"""Run entirely offline. COD26_PACK enables the archived mixed-operation stress trial."""
import http.client
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.parse import urlsplit

import menu_editor as editor
import stage
from test_stage import example, alternate
from test_expansion import generated
from transfer import differences


def request(sid, value):
    return {"edits": {sid: value}, "copies": []}


X = "g.cod26.1.0.b/1/3FBBBA5C@1/f32"


class MenuTests(unittest.TestCase):
    def test_alias_and_drift(self):
        base = example()
        for drift in (False, True):
            if drift:
                base[stage.PROFILES[0]] = base[stage.PROFILES[0]].replace(
                    bytes.fromhex("5cbabb3f019e00"), bytes.fromhex("5cbabb3f019f00"))
            state = editor.model(base)
            quick = next(p for p in state["pages"] if p["rid"] == "S004")
            self.assertEqual(quick["ids"], [] if drift else [X])
            self.assertEqual(state["controls"][X]["access"], "READ ONLY" if drift else "EDIT")
            if drift:
                with self.assertRaises(ValueError):
                    editor.assemble(base, None, request(X, "1.75"))

    def test_single_target_trial_and_replay(self):
        src = example()
        original = src.copy()
        with TemporaryDirectory() as root:
            plan = request(X, "1.75")
            a, b = [editor.build(src, None, plan, root) for _ in range(2)]
            self.assertEqual(src, original)
            self.assertNotEqual(a["trial"], b["trial"])
            self.assertEqual(a["stores"], 12)
            self.assertEqual([v["id"] for v in a["changes"]], [X])
            folder = Path(root) / a["trial"]
            editor.verify(src, None, folder)
            sheet = folder / "plan.json"
            sheet.write_text(sheet.read_text().replace("1.75", "2.0"))
            with self.assertRaises(ValueError):
                editor.verify(src, None, folder)

    def test_text_one_assignment_per_record(self):
        state = editor.model(example())
        text = editor.menu_text(state)
        lines = [s for s in text.splitlines() if s and not s.startswith("//")]
        self.assertEqual(len(lines), len(state["controls"]))
        self.assertEqual(sum("HorizontalStickSensitivity@1 =" in s for s in lines), 1)
        self.assertIn("Also shown   Controller", text)
        self.assertIn("Unknown_00000123@1", text)

    def test_reject_injected_access(self):
        src = example()
        for bad in [request(X, "5"), request(X, "NaN"), request(X, "2.5"), request(X, True),
                    request(X.replace("/1/", "/2/"), "1.75"), request(X.replace("@1", "@0"), "1.75"),
                    request(X.replace(".1.0.", ".pm.1.0."), "1.75"),
                    request("s.1.0.cod26.txt/0/ConfigCloudStorageEnabled@0/bool", "true"),
                    dict(request(X, "1.75"), folder="../trial"),
                    dict(request(X, "1.75"), copies=[X]), {"edits": {}, "copies": []}]:
            with self.assertRaises(ValueError):
                editor.assemble(src, None, bad)

    def test_donor_only_is_not_free_form(self):
        base, donor = generated(0), generated(1)
        picks = list(differences(base, donor))
        self.assertEqual(len(picks), 113)
        with self.assertRaises(ValueError):
            editor.assemble(base, donor, request(picks[0], "other"))
        for source, selection in [(None, picks), (base, picks), (donor, picks * 2)]:
            with self.assertRaises(ValueError):
                editor.assemble(base, source, {"edits": {}, "copies": selection})
        out, report = editor.assemble(base, donor, {"edits": {}, "copies": picks})
        self.assertEqual(out, donor)
        self.assertEqual(len(report["changes"]), len(picks))

    def test_http_build(self):
        with TemporaryDirectory() as root:
            httpd, address = editor.server(example(), None, Path(root))
            url = urlsplit(address)
            worker = Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
            worker.start()

            def send(path, raw=None, **headers):
                conn = http.client.HTTPConnection(url.netloc, timeout=5)
                h = {"Origin": "http://" + url.netloc, "Content-Type": "application/json"}
                conn.request("GET" if raw is None else "POST", path, raw, {**h, **headers})
                response = conn.getresponse()
                body = response.read()
                conn.close()
                self.assertEqual(response.getheader("Cache-Control"), "no-store")
                return response.status, body

            try:
                self.assertEqual(send("/state")[0], 404)
                self.assertEqual(send(url.path + "state", Host="external.invalid")[0], 404)
                for route in ["", "state.js", "menu.js", "menu.css", "state"]:
                    self.assertEqual(send(url.path + route)[0], 200)
                target = url.path + "build"
                body = json.dumps(request(X, "1.75"))
                self.assertEqual(send(target, body, Origin="null")[0], 403)
                self.assertEqual(send(target, body, **{"Content-Type": "text/plain"})[0], 403)
                self.assertEqual(send(target, '{"copies":[],"edits":{},"edits":{}}')[0], 400)
                self.assertEqual(list(Path(root).iterdir()), [])
                status, raw = send(target, body)
                self.assertEqual(status, 200)
                editor.verify(example(), None, Path(root) / json.loads(raw)["trial"])
            finally:
                httpd.shutdown()
                httpd.server_close()
                worker.join()

    def test_refresh_reconnects_and_last_tab_departure_closes(self):
        with TemporaryDirectory() as root:
            httpd, address = editor.server(example(), None, Path(root), departure_grace=0.35)
            url = urlsplit(address)
            worker = Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
            worker.start()
            first = "00000000-0000-4000-8000-000000000001"
            second = "00000000-0000-4000-8000-000000000002"
            third = "00000000-0000-4000-8000-000000000003"

            def post(action, page, origin=None):
                conn = http.client.HTTPConnection(url.netloc, timeout=5)
                conn.request("POST", url.path + action, json.dumps({"page": page}),
                             {"Origin": origin or "http://" + url.netloc,
                              "Content-Type": "application/json"})
                response = conn.getresponse()
                status = response.status
                response.read()
                conn.close()
                return status

            try:
                self.assertEqual(post("browser-open", first, "null"), 403)
                self.assertEqual(post("browser-open", "invalid"), 400)
                self.assertEqual(post("browser-open", first), 200)
                self.assertEqual(post("browser-depart", first), 200)
                self.assertEqual(post("browser-open", second), 200)
                worker.join(0.5)
                self.assertTrue(worker.is_alive(), "reload must cancel pending shutdown")
                self.assertEqual(post("browser-open", third), 200)
                self.assertEqual(post("browser-depart", second), 200)
                self.assertEqual(post("browser-depart", first), 200)
                worker.join(0.5)
                self.assertTrue(worker.is_alive(), "another active tab must keep the editor open")
                self.assertEqual(post("browser-depart", third), 200)
                worker.join(2)
                self.assertFalse(worker.is_alive(), "closing the last tab should stop the editor")
            finally:
                httpd.shutdown()
                httpd.server_close()
                worker.join()

    @unittest.skipUnless(os.getenv("COD26_PACK"), "set COD26_PACK to the original private ZIP")
    def test_full_menu_and_compound_trial(self):
        path = Path(os.environ["COD26_PACK"])
        src = stage.read_snapshot(path, "Live")[1]
        donor = stage.read_snapshot(path, "Oct", profiles_only=True)[1]
        state = editor.model(src, donor)
        self.assertEqual(state["counts"], {"EDIT": 544, "COPY ONLY": 113, "READ ONLY": 534})
        self.assertEqual(state["alternatives"], 13)
        self.assertTrue(all(len(p["ids"]) == p["variants"] for p in state["pages"]))
        ids = {sid for p in state["pages"] if p["evidence"] not in ("candidate", "shared")
               for sid in p["ids"]}
        self.assertEqual(len(ids), 589)
        edits = {editor.key(e): str(alternate(e)).lower() if e["kind"] == "bool" else str(alternate(e))
                 for e in stage.inspect(src)["controls"]}
        # A promoted field can still be restorable. Exercise only one path per ID.
        copies = [sid for sid in differences(src, donor) if sid not in edits]
        self.assertEqual(len(copies), 11)
        with TemporaryDirectory() as root:
            trial = editor.build(src, donor, dict(edits=edits, copies=copies), root)
            self.assertEqual(len(trial["changes"]), 555)
            editor.verify(src, donor, Path(root) / trial["trial"])


class KeybindSummaryTests(unittest.TestCase):
    def test_only_envelope_metadata_is_returned(self):
        name = "keybinds.cod26.kb"
        data = example()
        self.assertEqual(editor.model(data)["keybinds"],
                         {"status": "recognized", "size_bytes": 9, "payload_bytes": 0})
        data[name] += b"PRIVATE_BINDING!" * 18
        summary = editor.model(data)["keybinds"]
        self.assertEqual(summary["payload_bytes"], len(data[name]) - 9)
        self.assertNotIn("PRIVATE", str(summary))
        self.assertEqual(editor.keybind_summary({}), {"status": "missing"})
        self.assertEqual(editor.keybind_summary({name: b"invalid"}),
                         {"status": "unrecognized", "size_bytes": 7})
