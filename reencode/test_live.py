"""Live mode on temporary fake players trees only. Never touches a real players folder."""
import errno
import http.client
import io
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Event, Thread
import time
import unittest
from unittest import mock
from urllib.parse import urlsplit
import zipfile

import live
import menu_editor as editor
import stage
from test_stage import example

ACCOUNT = "1234567"
OTHER = "7654321"
X = "g.cod26.1.0.b/1/3FBBBA5C@1/f32"
MAIN = stage.PROFILES[0]
UNKNOWN = "g.cod26.1.0.b/1/00000123@1/opaque8"
REQUEST = {"edits": {X: "1.75"}, "copies": []}


def plant(root, account=ACCOUNT, stores=None):
    """A players folder: COD26 stores, older-title files and an empty folder."""
    stores = stores or example()
    folder = root / account
    folder.mkdir(parents=True)
    if not (root / live.SYSTEM).exists():
        (root / live.SYSTEM).write_bytes(stores[live.SYSTEM])
        (root / "s.1.0.cod25.txt").write_bytes(b"older title\r\n")
    for name in live.ACCOUNT_FILES:
        (folder / name).write_bytes(stores[name])
    (folder / "g.cod25.1.0.b").write_bytes(bytes(range(256)))
    (folder / "empty").mkdir()
    return root


def touch(folder, when, names=live.ACCOUNT_FILES):
    for name in names:
        os.utime(folder / name, (when, when))


def tree(root):
    dirs, files = live.listing(root)
    return dirs, {rel: (root / rel).read_bytes() for rel in files}


class Base(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.live = plant(self.tmp / "live" / "players")
        self.data = self.tmp / "data"
        patcher = mock.patch.object(live, "game_running", return_value=[])
        self.running = patcher.start()
        self.addCleanup(patcher.stop)
        names = mock.patch.object(live, "account_names", return_value={})
        self.names = names.start()
        self.addCleanup(names.stop)

    def wait(self, app, job):
        for _ in range(1500):
            view = app.view(job)
            if view["status"] != "running":
                return view
            time.sleep(0.02)
        self.fail("job did not finish")

    def ready(self, players=None):
        app = live.App(self.data, players or self.live)
        view = self.wait(app, app.startup())
        self.assertEqual(view["status"], "done", view["error"])
        return app

    def built(self, request=REQUEST):
        app = self.ready()
        result = app.build(request)
        return app, result, app.session.root / result["trial"]


class Discovery(Base):
    def setUp(self):
        super().setUp()
        self.local, self.profile, self.docs = (self.tmp / n for n in ("local", "profile", "docs"))
        env = mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.local), "USERPROFILE": str(self.profile)})
        env.start()
        self.addCleanup(env.stop)
        docs = mock.patch.object(live, "documents_folder", return_value=self.docs)
        self.documents = docs.start()
        self.addCleanup(docs.stop)

    def test_single_and_ignored_folders(self):
        root = plant(self.local / "Activision" / "Call of Duty" / "players")
        (root / "abc").mkdir()
        (root / "999").mkdir()
        (root / "999" / MAIN).write_bytes(b"partial")
        self.assertEqual(live.discover(), [(root, ACCOUNT)])
        app = live.App(self.data)
        view = self.wait(app, app.startup())
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual(view["result"]["account"], ACCOUNT)

    def test_documents_and_onedrive(self):
        docs = plant(self.docs / "Call of Duty" / "players")
        self.assertEqual(live.discover(), [(docs, ACCOUNT)])
        self.documents.return_value = None
        onedrive = plant(self.profile / "OneDrive" / "Documents" / "Call of Duty" / "players")
        self.assertEqual(live.discover(), [(onedrive, ACCOUNT)])
        self.documents.return_value = self.profile / "OneDrive" / "Documents"
        self.assertEqual(live.discover(), [(onedrive, ACCOUNT)])

    def three(self):
        root = plant(self.local / "Activision" / "Call of Duty" / "players")
        plant(root, OTHER)
        docs = plant(self.docs / "Call of Duty" / "players")
        start = time.time() - 10000
        touch(root / ACCOUNT, start)
        touch(root / OTHER, start + 500)
        touch(docs / ACCOUNT, start + 100)
        return root, docs

    def test_most_recent_account_without_choosing(self):
        root, docs = self.three()
        self.assertEqual(len(live.discover()), 3)
        app = live.App(self.data)
        view = self.wait(app, app.startup())
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual((Path(view["result"]["players"]), view["result"]["account"]), (root, OTHER))
        state = json.loads(app.state())["live"]
        self.assertTrue(state["account_label"].startswith("Account ending 4321 · last played "))
        self.assertEqual([(a["id"], a["selected"]) for a in state["accounts"]],
                         [(OTHER, True), (ACCOUNT + "-2", False), (ACCOUNT + "-0", False)])
        self.assertIn(str(docs), state["accounts"][1]["label"])
        self.assertRegex(state["accounts"][0]["last_active"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$")

    def test_tie_broken_by_any_file(self):
        root = plant(self.local / "Activision" / "Call of Duty" / "players")
        plant(root, OTHER)
        start = time.time() - 10000
        for account, extra in ((ACCOUNT, start + 50), (OTHER, start + 10)):
            touch(root / account, start)
            touch(root / account, extra, ["g.cod25.1.0.b"])
        self.assertEqual([e["account"] for e in live.ranked()], [ACCOUNT, OTHER])

    def test_switch_then_account(self):
        root, docs = self.three()
        app = live.App(self.data)
        self.wait(app, app.startup())
        job = app.switch()
        view = self.wait(app, job)
        self.assertEqual(view["status"], "choose")
        self.assertEqual([c["id"] for c in view["choices"]], [OTHER, ACCOUNT + "-2", ACCOUNT + "-0"])
        with self.assertRaises(live.Busy):
            app.state()
        with self.assertRaises(ValueError):
            app.account("../c0")
        job = app.account(ACCOUNT + "-2")
        self.assertEqual(app.startup(), job)
        view = self.wait(app, job)
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual(Path(view["result"]["players"]), docs)
        self.assertEqual(json.loads(app.state())["live"]["players"], str(docs))
        self.wait(app, app.start())
        self.assertEqual(app.session.live, docs)

    def test_cli_account_preference(self):
        root, docs = self.three()
        app = live.App(self.data, account=ACCOUNT)
        view = self.wait(app, app.startup())
        self.assertEqual(Path(view["result"]["players"]), docs)
        app = live.App(self.data, account="999")
        self.assertIn("999 was not found", self.wait(app, app.startup())["error"])

    def test_nothing_found_and_override(self):
        app = live.App(self.data)
        view = self.wait(app, app.startup())
        self.assertEqual(view["status"], "error")
        self.assertIn("--players", view["error"])
        with self.assertRaises(ValueError):
            live.discover(self.tmp / "missing")
        self.assertEqual(live.discover(self.live), [(self.live, ACCOUNT)])


class Names(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)

    def test_steam_login_users(self):
        config = self.tmp / "steam" / "config"
        config.mkdir(parents=True)
        sid = str(live.STEAM_BASE + int(ACCOUNT))
        (config / "loginusers.vdf").write_text('"users"\n{\n\t"%s"\n\t{\n\t\t"AccountName"\t\t"login"\n'
                                               '\t\t"PersonaName"\t\t"Persona \\"Q\\""\n\t}\n}\n' % sid)
        names = live.steam_names(self.tmp / "steam")
        self.assertEqual(names[ACCOUNT], 'Persona "Q"')
        self.assertEqual(names[sid], names[ACCOUNT])
        self.assertEqual(live.steam_names(self.tmp / "missing"), {})

    def test_battle_net_cache_and_saved_login(self):
        import sqlite3
        local, appdata = self.tmp / "local", self.tmp / "roaming"
        (local / "Battle.net" / "Account" / ACCOUNT).mkdir(parents=True)
        con = sqlite3.connect(str(local / "Battle.net" / "CachedData.db"))
        con.execute("CREATE TABLE login_cache (name TEXT, environment TEXT, battle_tag TEXT, "
                    "account_id_hi INT, account_id_lo INT, connected_environments TEXT)")
        con.execute("INSERT INTO login_cache VALUES ('x', 'us', 'Player#1234', 1, ?, '')", (int(ACCOUNT),))
        con.commit()
        con.close()
        self.assertEqual(live.battle_tags(local), {ACCOUNT: "Player#1234"})
        (local / "Battle.net" / "CachedData.db").write_bytes(b"not a database")
        self.assertEqual(live.battle_tags(local), {})
        self.assertEqual(live.battle_tags(self.tmp / "none"), {})

        (appdata / "Battle.net").mkdir(parents=True)
        (appdata / "Battle.net" / "Battle.net.config").write_text(
            json.dumps({"Client": {"SavedAccountNames": "jane@example.com"}}))
        self.assertEqual(live.battle_net_email(ACCOUNT, appdata, local), "Battle.net: j***@example.com")
        self.assertIsNone(live.battle_net_email(OTHER, appdata, local))
        (local / "Battle.net" / "Account" / OTHER).mkdir()
        self.assertIsNone(live.battle_net_email(ACCOUNT, appdata, local))

    def test_sources_combined_and_labels(self):
        local = self.tmp / "local"
        (local / "Battle.net").mkdir(parents=True)
        import sqlite3
        con = sqlite3.connect(str(local / "Battle.net" / "CachedData.db"))
        con.execute("CREATE TABLE login_cache (battle_tag TEXT, account_id_lo INT)")
        con.execute("INSERT INTO login_cache VALUES ('Player#1234', ?)", (int(OTHER),))
        con.commit()
        con.close()
        env = {"LOCALAPPDATA": str(local), "APPDATA": str(self.tmp / "roaming")}
        with mock.patch.dict(os.environ, env), mock.patch.object(live, "steam_path", return_value=None):
            self.assertEqual(live.account_names([ACCOUNT, OTHER]), {OTHER: "Player#1234"})
            root = plant(self.tmp / "players")
            plant(root, OTHER)
            labels = {e["account"]: e["label"] for e in live.ranked(root)}
        self.assertRegex(labels[OTHER], r"^Player#1234 · last played \d{4}-\d\d-\d\d \d\d:\d\d$")
        self.assertRegex(labels[ACCOUNT], r"^Account ending 4567 · last played ")


class Snapshots(Base):
    def record(self):
        seen = []
        tick = live.Job.tick

        def counting(job, label=None):
            tick(job, label)
            seen.append((job.step, job.total))

        patcher = mock.patch.object(live.Job, "tick", counting)
        patcher.start()
        self.addCleanup(patcher.stop)
        return seen

    def test_new_then_reuse_then_new(self):
        seen = self.record()
        files = len(live.listing(self.live)[1])
        first = self.ready()
        self.assertEqual([s for s, _ in seen], list(range(1, len(seen) + 1)))
        self.assertTrue(all(a[1] <= b[1] for a, b in zip(seen, seen[1:])))
        self.assertEqual(seen[-1], (4 * files + 26, 4 * files + 26))
        view = first.view(first.current.id)
        self.assertEqual(view["step"], view["total"])
        snap = first.session.snapshot
        self.assertEqual(tree(snap / "players"), tree(self.live))
        with zipfile.ZipFile(snap / "input.zip") as z:
            self.assertEqual(sorted(z.namelist()), sorted(stage.FILES))
        manifest = json.loads((snap / "manifest.json").read_text())
        self.assertEqual(manifest["account"], ACCOUNT)
        self.assertEqual(sorted(manifest["files"]), live.listing(self.live)[1])
        self.assertEqual(manifest["dirs"], [ACCOUNT, ACCOUNT + "/empty"])
        self.assertNotIn(":", snap.name)

        seen.clear()
        second = self.ready()
        self.assertEqual(second.session.snapshot, snap)
        self.assertEqual(seen[-1], (2 * files + 26, 2 * files + 26))
        self.assertEqual(json.loads((self.data / "state.json").read_text())["last_snapshot"], snap.name)

        (self.live / ACCOUNT / "g.cod25.1.0.b").write_bytes(b"changed by the older title")
        third = self.ready()
        self.assertNotEqual(third.session.snapshot, snap)
        self.assertEqual(len(list((self.data / "snapshots").iterdir())), 2)

    def test_damaged_snapshot_not_reused(self):
        snap = self.ready().session.snapshot
        (snap / "players" / "s.1.0.cod25.txt").write_bytes(b"tampered")
        self.assertNotEqual(self.ready().session.snapshot, snap)

    def test_drift_during_copy(self):
        copy = live.copy_file

        def busy_game(src, dst):
            copy(src, dst)
            if Path(src).name == "s.1.0.cod25.txt":
                Path(src).write_bytes(b"written during the copy")

        with mock.patch.object(live, "copy_file", busy_game):
            app = live.App(self.data, self.live)
            view = self.wait(app, app.startup())
        self.assertEqual(view["status"], "error")
        self.assertIn("changed while it was being copied", view["error"])
        names = [p.name for p in (self.data / "snapshots").iterdir()]
        self.assertEqual(len(names), 1)
        self.assertTrue(names[0].endswith("-failed"))
        self.assertEqual(live.history(self.data, ACCOUNT, self.live), [])

    def test_game_running_refused(self):
        self.running.return_value = ["cod.exe"]
        app = live.App(self.data, self.live)
        view = self.wait(app, app.startup())
        self.assertEqual(view["error"], live.RUNNING)
        self.assertFalse((self.data / "snapshots").exists())

    def test_links_refused(self):
        target = self.tmp / "elsewhere"
        target.mkdir()
        try:
            os.symlink(target, self.live / "linked", target_is_directory=True)
        except (OSError, NotImplementedError):
            with mock.patch.object(live, "is_link", lambda p: Path(p).name == ACCOUNT):
                with self.assertRaises(ValueError):
                    live.listing(self.live)
            return
        with self.assertRaises(ValueError):
            live.listing(self.live)


class GameFlags(unittest.TestCase):
    def test_only_uneditable_unplaced_records(self):
        base = example()
        after = dict(base)
        after[MAIN] = after[MAIN].replace(b"ABC123!?", b"ABD123!?").replace(
            bytes.fromhex("00002040"), bytes.fromhex("0000e03f"))
        after[live.SYSTEM] = after[live.SYSTEM].replace(b"0.500000", b"0.250000").replace(
            b"Enabled@0;57752;20945 = false", b"Enabled@0;57752;20945 = true")
        model = editor.model(base)
        self.assertEqual(model["controls"][X]["access"], "EDIT")
        flags = live.game_flags(model, base, after)
        self.assertEqual(sorted((f["file"], f["name"]) for f in flags),
                         [(MAIN, "Unknown_00000123"), (live.SYSTEM, "ConfigCloudStorageEnabled")])
        self.assertEqual(next(f for f in flags if f["file"] == MAIN)["new"], "0x414244313233213f")
        model["controls"][UNKNOWN]["trial"] = {"scale": 1}
        self.assertEqual([f["file"] for f in live.game_flags(model, base, after)], [live.SYSTEM])


class Building(Base):
    def test_full_tree_and_change_log(self):
        app, result, folder = self.built()
        self.assertEqual([c["id"] for c in result["changes"]], [X])
        self.assertEqual(Path(result["players"]), folder / "players")
        dirs, files = tree(folder / "players")
        source_dirs, source = tree(self.live)
        self.assertEqual(dirs, source_dirs)
        self.assertEqual(files.keys(), source.keys())
        self.assertEqual([k for k in files if files[k] != source[k]], [ACCOUNT + "/" + MAIN])
        text = Path(result["changes_txt"]).read_text(encoding="utf-8")
        self.assertIn("Account:          Account ending 4567 (folder " + ACCOUNT + ")\n", text)
        self.assertIn("Live players:     " + str(self.live), text)
        self.assertIn("Your changes (1)", text)
        self.assertIn("HorizontalStickSensitivity", text)
        self.assertIn("2.5 -> 1.75", text)
        self.assertRegex(text, r"Bytes \d+-\d+")
        self.assertIn(live.FLAGS + "\n  No earlier settings to compare with.", text)

    def test_zip_mode_build(self):
        with TemporaryDirectory() as root:
            app = live.App(session=live.Session(example(), None, Path(root)))
            self.assertEqual(app.view(app.startup())["status"], "done")
            result = app.build(REQUEST)
            self.assertIsNone(result["players"])
            self.assertIn("not applicable (copied ZIP)", Path(result["changes_txt"]).read_text())
            self.assertEqual(json.loads(app.state())["live"],
                             dict(mode="zip", players=None, account=None, account_label=None, accounts=[],
                                  snapshot=None, can_swap=False, game_flags=0))
            with self.assertRaises(ValueError):
                app.swap(result["trial"])
            opened = []
            app.opener = opened.append
            app.open(result["trial"])
            self.assertEqual(opened, [Path(root) / result["trial"]])
            view = self.wait(app, app.verify(result["trial"]))
            self.assertTrue(view["result"]["ok"], view["result"])

    def test_trial_names(self):
        app, result, folder = self.built()
        app.opener = lambda p: self.fail("must not open")
        for bad in ["../" + result["trial"], "trial-../x", "trial-missing", "plan.json", "", None, 5,
                    str(folder), result["trial"] + "/players"]:
            for call in (app.verify, app.open, app.swap):
                with self.assertRaises(ValueError):
                    call(bad)


class Verifying(Base):
    def run_verify(self, app, trial):
        view = self.wait(app, app.verify(trial))
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual(view["step"], view["total"])
        return view

    def test_pass_then_tampered(self):
        app, result, folder = self.built()
        files = len(live.listing(self.live)[1])
        view = self.run_verify(app, result["trial"])
        self.assertTrue(view["result"]["ok"], view["result"])
        self.assertEqual(view["total"], 17 + 1 + files + 1)
        self.assertTrue(json.loads((folder / "verify.json").read_text())["ok"])
        editor.verify(app.session.data, None, folder)

        other = folder / "players" / ACCOUNT / "g.cod25.1.0.b"
        raw = bytearray(other.read_bytes())
        raw[7] ^= 1
        other.write_bytes(bytes(raw))
        view = self.run_verify(app, result["trial"])
        self.assertFalse(view["result"]["ok"])
        self.assertEqual([c["label"] for c in view["result"]["checks"] if not c["ok"]],
                         ["Compare " + ACCOUNT + "/g.cod25.1.0.b"])
        self.assertFalse(json.loads((folder / "verify.json").read_text())["ok"])

    def test_tampered_staged_member(self):
        app, result, folder = self.built()
        store = folder / "players" / ACCOUNT / MAIN
        store.write_bytes(store.read_bytes().replace(b"ABC123!?", b"ABC123!!"))
        view = self.run_verify(app, result["trial"])
        failed = [c["label"] for c in view["result"]["checks"] if not c["ok"]]
        self.assertEqual(failed, ["Compare " + ACCOUNT + "/" + MAIN])


class Swapping(Base):
    def swap(self, app, trial):
        view = self.wait(app, app.swap(trial))
        self.assertEqual(view["step"], view["total"]) if view["status"] == "done" else None
        return view

    def test_success_then_game_flags(self):
        original = tree(self.live)
        app, result, folder = self.built()
        view = self.swap(app, result["trial"])
        self.assertEqual(view["status"], "done", view["error"])
        archive = Path(view["result"]["archive"])
        self.assertRegex(archive.name, r"^\d{4}-\d\d-\d\d \d\d-\d\d-\d\d - account " + ACCOUNT +
                         r" - before swap - 1 changes \(trial-[a-z0-9_]+\)$")
        self.assertEqual(archive.parent, self.data / "archive")
        self.assertEqual(tree(archive / "players"), original)
        self.assertEqual(tree(self.live), tree(folder / "players"))
        self.assertEqual(Path(view["result"]["changes_txt"]).read_bytes(), (folder / "CHANGES.txt").read_bytes())
        self.assertFalse((self.live.parent / live.INCOMING).exists())
        self.assertEqual(sorted(p.name for p in self.live.parent.iterdir()), ["players"])
        self.assertFalse(json.loads(app.state())["live"]["can_swap"])
        swap = json.loads((self.data / "state.json").read_text())["last_swap"]
        self.assertEqual(Path(swap["players"]), folder / "players")

        main = self.live / ACCOUNT / MAIN
        main.write_bytes(main.read_bytes().replace(b"ABC123!?", b"ABD123!?"))
        system = self.live / live.SYSTEM
        system.write_bytes(system.read_bytes().replace(b"0.500000", b"0.250000"))
        view = self.wait(app, app.start())
        self.assertEqual(view["status"], "done", view["error"])
        state = json.loads(app.state())["live"]
        self.assertEqual((state["game_flags"], state["can_swap"]), (1, True))
        result = app.build({"edits": {X: "2.0"}, "copies": []})
        self.assertEqual([c["id"] for c in result["changes"]], [X])
        text = Path(result["changes_txt"]).read_text(encoding="utf-8")
        flags = text[text.index(live.FLAGS):]
        self.assertIn("Compared with last swapped-in config", flags)
        self.assertIn("Unknown_00000123 (" + MAIN + ", 00000123@1): 0x414243313233213f -> 0x414244313233213f",
                      flags)
        self.assertNotIn("Volume", flags)
        self.assertNotIn("Unknown_00000123", text[:text.index(live.FLAGS)])

    def test_refused_when_live_changed(self):
        app, result, folder = self.built()
        (self.live / "s.1.0.cod25.txt").write_bytes(b"newer")
        before = tree(self.live)
        view = self.swap(app, result["trial"])
        self.assertEqual(view["error"], live.MOVED)
        self.assertEqual(tree(self.live), before)
        self.assertFalse((self.data / "archive").exists())

    def test_refused_when_game_running(self):
        app, result, folder = self.built()
        before = tree(self.live)
        self.running.return_value = ["blackops7.exe"]
        view = self.swap(app, result["trial"])
        self.assertEqual(view["error"], live.RUNNING)
        self.assertEqual(tree(self.live), before)

    def test_refused_when_verify_fails(self):
        app, result, folder = self.built()
        (folder / "players" / "s.1.0.cod25.txt").write_bytes(b"tampered")
        view = self.swap(app, result["trial"])
        self.assertIn("Verification failed", view["error"])
        self.assertFalse((self.data / "archive").exists())

    def test_install_copy_fails_before_live_moves(self):
        original = tree(self.live)
        app, result, folder = self.built()
        copy = live.copy_file

        def failing(src, dst):
            if live.INCOMING in str(dst) and Path(dst).name == MAIN:
                raise OSError(errno.ENOSPC, "No space left on device", str(dst))
            copy(src, dst)

        with mock.patch.object(live, "copy_file", failing):
            view = self.swap(app, result["trial"])
        self.assertEqual(view["status"], "error")
        self.assertIn("No space left", view["error"])
        self.assertIn("not changed", view["error"])
        self.assertEqual(tree(self.live), original)
        self.assertEqual(sorted(p.name for p in self.live.parent.iterdir()), ["players"])
        self.assertFalse((self.data / "archive").exists())

    def test_rollback_when_install_rename_fails(self):
        original = tree(self.live)
        app, result, folder = self.built()
        replace = os.replace

        def install_fails(src, dst):
            if Path(src).name == live.INCOMING:
                raise OSError(errno.EACCES, "Access is denied", str(dst))
            replace(src, dst)

        with mock.patch.object(live.os, "replace", install_fails):
            view = self.swap(app, result["trial"])
        self.assertIn("restored", view["error"])
        self.assertEqual(tree(self.live), original)
        self.assertEqual(sorted(p.name for p in self.live.parent.iterdir()), ["players"])
        self.assertEqual(list((self.data / "archive").iterdir()), [])

    def test_rollback_when_final_check_fails(self):
        original = tree(self.live)
        app, result, folder = self.built()
        replace = os.replace

        def corrupting(src, dst):
            replace(src, dst)
            if Path(src).name == live.INCOMING:
                (Path(dst) / "s.1.0.cod25.txt").write_bytes(b"corrupted after install")

        with mock.patch.object(live.os, "replace", corrupting):
            view = self.swap(app, result["trial"])
        self.assertIn("installed settings do not match", view["error"])
        self.assertEqual(tree(self.live), original)

    def test_cross_device_move(self):
        src = plant(self.tmp / "a" / "players")
        expected = tree(src)
        dst = self.tmp / "b"
        dst.mkdir()
        replace = os.replace

        def other_volume(a, b):
            if Path(a) == src:
                raise OSError(errno.EXDEV, "Invalid cross-device link")
            replace(a, b)

        done = []
        with mock.patch.object(live.os, "replace", other_volume):
            live.move_tree(src, dst / "players", lambda: done.append(True))
        self.assertEqual(done, [True])
        self.assertFalse(src.exists())
        self.assertEqual(tree(dst / "players"), expected)


def members(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return {i.filename: z.read(i) for i in z.infolist()}


def pack(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, raw in files.items():
            z.writestr(name, raw)
    return stream.getvalue()


class Archive(Base):
    def test_named_backup_lists_and_imports(self):
        app = self.ready()
        saved = app.backup("  Before ranked ")
        folder = Path(saved["archive"])
        self.assertRegex(folder.name, r"^\d{4}-\d\d-\d\d \d\d-\d\d-\d\d - account " + ACCOUNT + " - Before ranked$")
        self.assertEqual((folder.parent, saved["id"]), (self.data / "archive", folder.name))
        self.assertEqual(tree(folder / "players"), tree(self.live))
        self.assertEqual(app.backup("Before ranked")["id"], folder.name + " (2)")
        listed = app.archives()
        self.assertEqual([(e["label"], e["accounts"], e["current"]) for e in listed],
                         [("Before ranked (2)", [ACCOUNT], True), ("Before ranked", [ACCOUNT], True)])
        self.assertEqual(app.archived(saved["id"]), live.read_stores(self.live, ACCOUNT))
        opened = []
        app.opener = opened.append
        self.assertEqual(app.reveal(saved["id"]), {"ok": True})
        self.assertEqual(opened, [folder / "players"])
        for bad in ("", " ", "a/b", "a\\b", "..", "x.", "con:", "x" * 61, None, 5):
            with self.assertRaises(ValueError):
                app.backup(bad)
        for bad in ("../" + saved["id"], "missing", None):
            with self.assertRaises(ValueError):
                app.archived(bad)
        (self.data / "archive" / "partial" / "players").mkdir(parents=True)
        self.assertEqual(len(app.archives()), 2)

    def test_backup_refuses_a_changed_folder(self):
        app = self.ready()
        (self.live / ACCOUNT / MAIN).write_bytes(b"changed by the game")
        with self.assertRaisesRegex(ValueError, "changed since the app opened"):
            app.backup("Later")
        self.assertFalse((self.data / "archive").exists())

    def test_swap_archive_is_listed(self):
        app, result, folder = self.built()
        self.assertEqual(self.wait(app, app.swap(folder.name))["status"], "done")
        app = self.ready()
        [entry] = app.archives()
        self.assertTrue(entry["label"].startswith("before swap - 1 changes (trial-"))
        self.assertEqual(app.archived(entry["id"]), example())

    def test_players_zip_round_trip(self):
        app = self.ready()
        stores = editor.assemble(app.session.data, None, REQUEST)[0]
        raw = live.players_zip(app.session, stores)
        dirs, files = live.listing(self.live)
        found = members(raw)
        self.assertEqual(set(found), {"players/" + d + "/" for d in dirs} | {"players/" + f for f in files})
        self.assertEqual(found["players/" + ACCOUNT + "/g.cod25.1.0.b"], bytes(range(256)))
        self.assertEqual(live.read_players_zip(raw), (ACCOUNT, stores))
        renamed = {k.replace("players/", "My folder/"): v for k, v in found.items()}
        self.assertEqual(live.read_players_zip(pack(renamed)), (ACCOUNT, stores))
        bare = {k[len("players/"):]: v for k, v in found.items() if not k.endswith("/")}
        self.assertEqual(live.read_players_zip(pack(bare)), (ACCOUNT, stores))

    def test_players_zip_rejects(self):
        files = {"players/" + live.SYSTEM: example()[live.SYSTEM]}
        files.update({"players/" + ACCOUNT + "/" + n: example()[n] for n in live.ACCOUNT_FILES})
        two = dict(files, **{"players/" + OTHER + "/" + n: example()[n] for n in live.ACCOUNT_FILES})
        self.assertEqual(live.read_players_zip(pack(two), OTHER)[0], OTHER)
        cases = [(pack(two), "2 accounts"), (pack({k: v for k, v in files.items() if not k.endswith(MAIN)}),
                                             "No COD26 account folder"),
                 (pack({**files, "other/readme.txt": b"x"}), "whole players folder"),
                 (pack({**files, "players/../x": b"x"}), "Unsupported path"),
                 (pack({**files, "copy/" + live.SYSTEM: b"x"}), "whole players folder"),
                 (pack({ACCOUNT + "/" + n: example()[n] for n in live.ACCOUNT_FILES}), "whole players folder"),
                 (b"", "too large"), (b"x" * (live.FOLDER_LIMIT + 1), "too large")]
        for raw, message in cases:
            with self.assertRaisesRegex(ValueError, message):
                live.read_players_zip(raw)
        with self.assertRaises(zipfile.BadZipFile):
            live.read_players_zip(b"not a zip")


class Http(Base):
    def start(self, app):
        httpd, address = editor.server(app=app)
        url = urlsplit(address)
        self.netloc, self.prefix = url.netloc, url.path
        worker = Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
        worker.start()

        def close():
            httpd.shutdown()
            httpd.server_close()
            worker.join(5)
        self.addCleanup(close)

        def send(part, body=None, **headers):
            conn = http.client.HTTPConnection(url.netloc, timeout=10)
            h = {"Origin": "http://" + url.netloc, "Content-Type": "application/json", **headers}
            conn.request("GET" if body is None else "POST", url.path + part,
                         None if body is None else json.dumps(body), h)
            response = conn.getresponse()
            raw = response.read()
            conn.close()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, json.loads(raw) if raw else None

        def poll(job):
            for _ in range(1500):
                status, view = send("job/" + job)
                self.assertEqual(status, 200)
                if view["status"] != "running":
                    return view
                time.sleep(0.02)
            self.fail("job did not finish")

        return worker, send, poll

    def test_live_routes(self):
        gate = Event()
        self.running.side_effect = lambda: (gate.wait(10), [])[1]
        app = live.App(self.data, self.live)
        opened = []
        app.opener = opened.append
        worker, send, poll = self.start(app)
        status, body = send("startup")
        self.assertEqual(status, 200)
        job = body["job"]
        self.assertEqual(send("state"), (409, {"error": "loading"}))
        self.assertEqual(send("build", REQUEST)[0], 409)
        gate.set()
        self.assertEqual(poll(job)["status"], "done")
        self.assertEqual(send("startup")[1], {"job": job})
        status, state = send("state")
        self.assertEqual(state["live"]["mode"], "live")
        self.assertEqual(state["live"]["account"], ACCOUNT)
        self.assertTrue(state["live"]["can_swap"])
        self.assertIn("controls", state)
        self.assertEqual(send("job/" + "0" * 24)[0], 404)

        self.assertEqual(send("build", REQUEST, Origin="null")[0], 403)
        status, result = send("build", REQUEST)
        self.assertEqual(status, 200)
        self.assertEqual(set(result), {"trial", "changes", "stores", "players", "changes_txt"})
        trial = result["trial"]
        self.assertEqual(send("verify", {"trial": "../" + trial})[0], 400)
        self.assertEqual(send("verify", {"trial": trial, "x": 1})[0], 400)
        status, body = send("verify", {"trial": trial})
        view = poll(body["job"])
        self.assertTrue(view["result"]["ok"])
        self.assertEqual(view["kind"], "verify")
        self.assertEqual(send("open", {"trial": trial}), (200, {"ok": True}))
        self.assertEqual(opened, [Path(result["players"])])

        status, body = send("swap", {"trial": trial})
        self.assertEqual(status, 200)
        view = poll(body["job"])
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual(set(view["result"]), {"archive", "changes_txt", "players"})
        self.assertEqual(tree(self.live), tree(Path(result["players"])))

        status, body = send("reload", {})
        self.assertEqual(status, 200)
        self.assertEqual(poll(body["job"])["status"], "done")
        status, body = send("switch", {})
        view = poll(body["job"])
        self.assertEqual((view["status"], [c["id"] for c in view["choices"]]), ("choose", [ACCOUNT]))
        self.assertEqual(send("state")[0], 409)
        status, body = send("account", {"id": ACCOUNT})
        self.assertEqual(poll(body["job"])["status"], "done")
        self.assertTrue(send("state")[1]["live"]["accounts"][0]["selected"])
        self.assertEqual(send("reload", {"x": 1})[0], 400)
        self.assertEqual(send("shutdown", {}), (200, {"ok": True}))
        worker.join(5)
        self.assertFalse(worker.is_alive())

    def test_backup_share_import_routes(self):
        app = self.ready()
        opened = []
        app.opener = opened.append
        worker, send, poll = self.start(app)

        def raw_post(part, body, media):
            conn = http.client.HTTPConnection(self.netloc, timeout=10)
            conn.request("POST", self.prefix + part, body, {"Origin": "http://" + self.netloc, "Content-Type": media})
            response = conn.getresponse()
            data = response.read()
            conn.close()
            return response.status, response.getheader("Content-Type"), data

        self.assertEqual(send("archives", {}), (200, {"archives": []}))
        self.assertEqual(send("backup", {"name": "a/b"})[0], 400)
        status, saved = send("backup", {"name": "Mine"})
        self.assertEqual(status, 200)
        status, listed = send("archives", {})
        self.assertEqual([(e["id"], e["label"], e["current"]) for e in listed["archives"]],
                         [(saved["id"], "Mine", True)])
        self.assertEqual(send("reveal", {"archive": saved["id"]}), (200, {"ok": True}))
        self.assertEqual(opened, [Path(saved["archive"]) / "players"])
        self.assertEqual(send("restore", {"archive": "missing"})[0], 400)
        status, preview = send("restore", {"archive": saved["id"]})
        self.assertEqual((status, preview["values"][X]), (200, "2.5"))
        self.assertEqual(preview["match"], {"pc": False, "player": True, "vendor": None})

        status, media, shared = raw_post("share", json.dumps({"changes": REQUEST}), "application/json")
        self.assertEqual((status, media), (200, "application/zip"))
        self.assertEqual(live.read_players_zip(shared), (live.SHARED, editor.assemble(example(), None, REQUEST)[0]))
        self.assertEqual(set(members(shared)), {"players/" + live.SYSTEM} |
                         {"players/0/" + n for n in live.ACCOUNT_FILES})
        status, media, plain = raw_post("share", json.dumps({"changes": None}), "application/json")
        self.assertEqual(live.read_players_zip(plain), (live.SHARED, example()))
        self.assertEqual(send("share", {"changes": {"edits": {}, "copies": []}})[0], 400)
        status, _, body = raw_post("restore", shared, "application/zip")
        self.assertEqual((status, json.loads(body)["values"][X]), (200, "1.75"))
        self.assertFalse(json.loads(body)["match"]["player"])
        status, _, body = raw_post("restore", b"PK not really", "application/zip")
        self.assertEqual((status, json.loads(body)["error"]), (400, "Choose a ZIP of a whole players folder."))
        self.assertEqual(raw_post("restore", shared, "text/plain")[0], 403)

        trial = send("build", REQUEST)[1]["trial"]
        status, media, download = raw_post("download", json.dumps({"trial": trial}), "application/json")
        self.assertEqual((status, media), (200, "application/zip"))
        self.assertEqual(live.read_players_zip(download), (ACCOUNT, editor.assemble(example(), None, REQUEST)[0]))
        self.assertEqual(members(download)["players/" + ACCOUNT + "/g.cod25.1.0.b"], bytes(range(256)))
        self.assertEqual(tree(self.live), tree(Path(saved["archive"]) / "players"))

    def test_zip_routes(self):
        with TemporaryDirectory() as root:
            app = live.App(session=live.Session(example(), None, Path(root)))
            worker, send, poll = self.start(app)
            view = poll(send("startup")[1]["job"])
            self.assertEqual(view["status"], "done")
            self.assertEqual(send("state")[1]["live"]["mode"], "zip")
            status, result = send("build", REQUEST)
            self.assertIsNone(result["players"])
            self.assertEqual(send("swap", {"trial": result["trial"]})[0], 400)
            self.assertEqual(send("account", {"id": "c0"})[0], 400)
            self.assertEqual(send("switch", {})[0], 400)
            self.assertEqual(poll(send("verify", {"trial": result["trial"]})[1]["job"])["result"]["ok"], True)


@unittest.skipUnless(os.getenv("COD26_INPUT_ZIP"), "set COD26_INPUT_ZIP to a private twelve-store input ZIP")
class RealStores(Base):
    def test_build_verify_swap_on_a_copy(self):
        stores = stage.read_snapshot(Path(os.environ["COD26_INPUT_ZIP"]))[1]
        self.live = plant(self.tmp / "real" / "players", stores=stores)
        app = self.ready()
        entry = next(e for e in stage.inspect(stores)["controls"] if e["kind"] == "f32")
        from test_stage import alternate
        result = app.build({"edits": {editor.key(entry): str(alternate(entry))}, "copies": []})
        view = self.wait(app, app.verify(result["trial"]))
        self.assertTrue(view["result"]["ok"], view["result"])
        view = self.wait(app, app.swap(result["trial"]))
        self.assertEqual(view["status"], "done", view["error"])
        self.assertEqual(tree(self.live), tree(Path(result["players"])))


if __name__ == "__main__":
    unittest.main()
