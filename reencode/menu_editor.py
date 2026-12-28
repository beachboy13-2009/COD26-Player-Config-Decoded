"""Local settings menu. With no archive, retrieves the live players folder (live mode).
With a copied archive, rebuilds or verifies a fresh, private offline trial (ZIP mode)."""
import argparse
from collections import Counter
import struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import re
import sys
import tempfile
from threading import Lock, Thread, Timer
import webbrowser
import zipfile
import zlib

import stage
import experimental
import favorites
import presets
import specifics
import branches
import standard
from decode import check
from menu_paths import signature
from menu_text import render as menu_text
from option_registry import BY_ID
from player_text import typed, save_bytes
from recover import selector, paired_tokens
from reference import classify, export
from transfer import profiles, differences, transfer
from validate_export import validate

ASSETS = Path(__file__).with_name("menu")
TYPES = {"display.js": ("display.js", "text/javascript"), "portable.js": ("portable.js", "text/javascript"),
         "": ("index.html", "text/html"), "menu.css": ("menu.css", "text/css"),
         "menu.js": ("menu.js", "text/javascript"), "state.js": ("state.js", "text/javascript")}
VERSION = "cod26-menu-v1"
READING = "COD26-Menu-Reference.txt"


def key(entry):
    return selector(tuple(entry[k] for k in ("file", "section", "key", "kind")))


def records(data):
    result = {}
    for name in stage.PROFILES + stage.TEXTS:
        for row in stage.parse_store(name, data[name])[0]:
            sid = selector(stage.identity(row))
            check(sid not in result, "duplicate store identity")
            result[sid] = row
    return result


def keybind_summary(data):
    """Report the observed envelope only, never the binding bytes or an inferred count."""
    raw = data.get("keybinds.cod26.kb")
    if raw is None:
        return {"status": "missing"}
    if len(raw) < 9 or raw[:4] != b"codk":
        return {"status": "unrecognized", "size_bytes": len(raw)}
    return {"status": "recognized", "size_bytes": len(raw), "payload_bytes": len(raw) - 9}


def model(data, donor=None):
    sheet = stage.inspect(data)
    direct = {key(e): e for e in sheet["controls"]}
    copy = profiles(data)
    alternatives = differences(data, donor) if donor else {}
    controls, matching = {}, {}
    for sid, row in records(data).items():
        sig = signature(row)
        file, section, field, kind, a, b = sig
        matching[sig] = sid
        entry = direct.get(sid)
        if file in stage.PROFILES:
            classify(row)
            name = row.get("ui_alias") or row["name"] or "Unknown_" + field.split("@")[0]
            status = row["name_status"]
            options = BY_ID.get(row["field_id"], []) if row["identifier_match"] else []
        else:
            name, status, options = field.split("@")[0], "native", []
        access = "EDIT" if entry else "COPY ONLY" if sid in copy else "READ ONLY"
        controls[sid] = dict(file=file, section=section, key=field, kind=kind, a=a, b=b,
                             name=name, confidence=status, access=access, current=row["value"] if row["kind"] == "text" else stage.display(row),
                             domain=entry["domain"] if entry else "", basis=entry["basis"] if entry else "",
                             donor=stage.display(alternatives[sid][1]) if sid in alternatives else None,
                             historical=[{"caption": o["caption"], "choices": o.get("choice_captions", [])}
                                         for o in options if o.get("caption")])
        listed = specifics.entry(row)
        if listed:
            controls[sid].update(local=listed["scope"], why=listed["reason"])
            if listed["vendors"]:
                controls[sid]["vendor"] = listed["vendors"].get("*", "choice")
        info = presets.portable(row, entry, sid in copy)
        if info:
            controls[sid]["portable"] = info
            if sid in alternatives:
                try:
                    controls[sid]["donorChoice"] = presets.donor_record(alternatives[sid][1])
                except ValueError:
                    pass
        guide = experimental.match(row)
        if guide:
            controls[sid]["trial"] = guide
        if specifics.risky(row, entry, guide):
            controls[sid]["risky"] = True
    # Resolve independently. If a descriptor changed, never fall back to a same-ID sibling.
    pages = [dict(page, label=branches.MW4.get(page["rid"], page["label"]),
                  ids=[matching[s] for s in links if s in matching])
             for page, links in standard.PAGES.values()]
    extras = standard.extras(pages, controls)
    return dict(pages=pages, extras=extras, favorites=favorites.shown(dict(pages=pages, extras=extras, controls=controls,
                                  favorites=favorites.lists(data, pages + extras, controls))),
                keybinds=keybind_summary(data),
                controls=controls, donor=bool(donor), alternatives=len(alternatives),
                counts=Counter(c["access"] for c in controls.values()))


def assemble(data, donor, request):
    if isinstance(request, dict) and set(request) == {"original"} and request["original"] is True:
        # An explicit unchanged generation still follows the full build and readback path.
        out, audit = stage.stage(data, stage.inspect(data))
        check(out == data, "Unexpected changes in original config.")
        return out, dict(format=VERSION, source=audit["source"], output=audit["output"],
                         changes=[], reverse_verified=True, game_acceptance="untested", steps=audit)
    check(isinstance(request, dict) and {"edits","copies"} <= request.keys()
          and request.keys() <= {"edits","copies","experimental","choices","companions"},
          "invalid request")
    choices = request.get("choices", {})
    check(isinstance(choices,dict) and (choices or "choices" not in request), "Invalid saved choices.")
    companions = request.get("companions", {})
    check(isinstance(companions,dict) and (companions or "companions" not in request), "Invalid companion flags.")
    trials = request.get("experimental", {})
    check(isinstance(trials, dict) and (trials or "experimental" not in request), "invalid experimental selection")
    edits, copies = request["edits"], request["copies"]
    check(isinstance(edits, dict) and isinstance(copies, list) and (edits or copies or trials or choices),
          "choose at least one change")
    check(all(isinstance(s, str) for s in copies) and len(copies) == len(set(copies))
          and not set(edits).intersection(copies) and trials.keys().isdisjoint(set(edits).union(copies))
          and choices.keys().isdisjoint(set(edits).union(copies,trials))
          and companions.keys().isdisjoint(set(edits).union(copies,trials,choices)),
          "conflicting selections")
    sheet = stage.inspect(data)
    direct = {key(e): e for e in sheet["controls"]}
    check(edits.keys() <= direct.keys(), "unknown or non-editable selection")
    for sid, raw in edits.items():
        check(isinstance(raw, str) and len(raw) <= 255, "invalid value")
        entry = direct[sid]
        entry["new"] = typed(entry["kind"], raw)
    out, audit = stage.stage(data, sheet)
    if copies:
        check(donor is not None, "a matching donor ZIP is required")
        out, copied = transfer(out, donor, copies)
        audit["transfer"] = copied
    if choices:
        out, audit["choices"] = presets.apply_choices(out, records(out), choices)
    if trials:
        out, audit["experimental"] = experimental.apply(out, records(out), trials)
    if companions:
        out, audit["companions"] = presets.apply_companions(out, records(out), companions, edits)
    # Verify the composed result against the original, including both edits in the same store.
    before, after = records(data), records(out)
    check(before.keys() == after.keys(), "field list changed")
    changed = []
    for sid, old in before.items():
        new = after[sid]
        check(signature(new) == signature(old), "record signature drift")
        if old["raw_le"] != new["raw_le"]:
            changed.append(dict(id=sid, before=stage.display(old), stored=stage.display(new)))
    paired = paired_tokens(before, edits)
    check({e["id"] for e in changed} == set(edits).union(copies, trials, choices, companions, paired),
          "unexpected changed records")
    check(all(data[n] == out[n] for n in stage.EXTRA), "unexpected container change")
    report = dict(format=VERSION, source=sheet["source"], output={n: stage.fingerprint(out[n]) for n in out},
                  changes=changed, reverse_verified=True, game_acceptance="untested", steps=audit)
    return out, report


def build(data, donor, request, root):
    out, report = assemble(data, donor, request)
    folder = Path(tempfile.mkdtemp(prefix="trial-", dir=root))
    bundle = folder / "staged.zip"
    plan = dict(format=VERSION, source=report["source"], request=request)
    save_bytes(folder / "plan.json", (stage.canonical(plan) + "\n").encode())
    stage.write_bundle(bundle, out, report)
    export(bundle, folder / "readback")
    save_bytes(folder / "readback" / READING, menu_text(model(out)).encode())
    verify_output(folder, out, report)
    return dict(trial=folder.name, changes=report["changes"], stores=len(out))


def verify_output(folder, out, report):
    bundle = folder / "staged.zip"
    stage.verify_zip(bundle, out, report)
    count, _ = validate(bundle, folder / "readback")
    check(count == len(stage.FILES), "incomplete readback")
    check((folder / "readback" / READING).read_bytes() == menu_text(model(out)).encode(),
          "menu reference mismatch")


def restore_plan(request):
    return isinstance(request, dict) and set(request) == {"restore"} and isinstance(request.get("restore"), str)


def verification(data, donor, folder, *, restore_source=None):
    """Ordered (label, check) pairs. Each check raises ValueError. Together they equal verify_output."""
    bundle = folder / "staged.zip"
    replay = {}

    def plan():
        sheet = stage.load_sheet(folder / "plan.json")
        check(isinstance(sheet, dict) and sheet.get("format") == VERSION
              and sheet.get("source") == stage.inspect(data)["source"] and "request" in sheet, "wrong source or plan")
        if restore_plan(sheet["request"]):
            info = sheet.get("restore")
            check(isinstance(info, dict) and info.get("archive") == sheet["request"]["restore"]
                  and isinstance(info.get("players"), str) and isinstance(info.get("account"), str),
                  "wrong restore plan")
            check(restore_source is not None and info["players"] == str(restore_source), "Untrusted backup plan.")
            players = restore_source
            check(players.is_dir(), "the archived backup is missing")
            import live
            out = live.parse_players(players, info["account"])
            check({n: stage.fingerprint(out[n]) for n in stage.FILES} == info.get("output"),
                  "archived stores changed after the restoration trial was staged")
            report = dict(format=VERSION, source=sheet["source"], output=info["output"],
                          changes=live.restore_changes(data, out), reverse_verified=True,
                          game_acceptance="untested",
                          steps=dict(restore=info["archive"], copied="archived players folder"))
            replay["out"], replay["report"] = out, report
            return
        replay["out"], replay["report"] = assemble(data, donor, sheet["request"])

    def replayed():
        check("out" in replay, "not checked because the plan could not be replayed")
        return replay["out"], replay["report"]

    def members():
        with zipfile.ZipFile(bundle) as z:
            check(Counter(z.namelist()) == Counter((*stage.FILES, "audit.json")), "unexpected ZIP members")

    def member(name):
        def compare():
            out, report = replayed()
            expected = stage.canonical(report).encode() if name == "audit.json" else out[name]
            with zipfile.ZipFile(bundle) as z:
                check(name in z.namelist() and z.getinfo(name).file_size <= stage.MAX
                      and z.read(name) == expected, "output mismatch in " + name)
        return compare

    def ledger():
        count, _ = validate(bundle, folder / "readback")
        check(count == len(stage.FILES), "incomplete readback")

    def reference():
        check((folder / "readback" / READING).read_bytes() == menu_text(model(replayed()[0])).encode(),
              "menu reference mismatch")

    return [("Replay plan from the source settings", plan), ("Staged ZIP holds the expected members", members),
            *[("Compare staged " + n, member(n)) for n in (*stage.FILES, "audit.json")],
            ("Decoded readback ledger", ledger), ("Menu reference text", reference)]


def verify(data, donor, folder):
    for _, step in verification(data, donor, folder):
        step()


POSTS = ("share", "share-preview", "archives", "backup", "restore", "restore-preview", "restore-backup", "preview_backup",
         "restore_backup", "import-downloads", "download", "reveal", "build", "verify", "open", "swap",
         "reload", "shutdown", "browser-open", "browser-depart", "account", "switch", "pins", "stars")
EXCHANGES = ("share", "share-preview", "archives", "backup", "restore", "restore-preview", "restore-backup", "preview_backup",
             "restore_backup", "import-downloads", "download")
FOLDER_ERRORS = (ValueError, KeyError, TypeError, OSError, OverflowError, RuntimeError, struct.error, EOFError,
                 zipfile.BadZipFile, zipfile.LargeZipFile, zlib.error)


class BrowserPresence:
    """Distinguish a tab closing from a navigation that opens a replacement page."""
    def __init__(self, app, grace):
        self.app, self.grace = app, grace
        self.pages, self.lock, self.generation = set(), Lock(), 0

    def opened(self, page):
        with self.lock:
            self.pages.add(page)
            self.generation += 1

    def departed(self, page):
        with self.lock:
            if page not in self.pages:
                return
            self.pages.remove(page)
            if self.pages:
                return
            self.generation += 1
            timer = Timer(self.grace, self.finish, (self.generation,))
            timer.daemon = True
            timer.start()

    def finish(self, generation):
        import live
        with self.lock:
            if self.pages or self.generation != generation:
                return
            try:
                self.app.shutdown()
            except live.Busy:
                # Never interrupt a settings swap, even if the browser disappeared.
                return
            if self.app.stop:
                self.app.stop()


def server(data=None, donor=None, root=None, app=None, departure_grace=8):
    import live
    if app is None:
        app = live.App(session=live.Session(data, donor, Path(root)))
    prefix = "/" + secrets.token_hex(24) + "/"
    presence = BrowserPresence(app, departure_grace)

    def exchange(part, body):
        session = app._ready()
        if part == "restore":
            # Share settings ZIP, whole players ZIP, a Downloads pick, or an archived backup (restore flow).
            try:
                if isinstance(body, bytes):
                    raw = body
                elif isinstance(body, dict) and set(body) in ({"file"}, {"file", "source"}):
                    raw = live.read_import_download_bytes(body["file"], body.get("source"), session.account)
                elif isinstance(body, dict) and set(body) == {"archive"}:
                    raw = None
                    account, files = app.imported(body["archive"])
                else:
                    check(False, "Invalid import request.")
                if raw is not None:
                    sheet = presets.read_share_sheet(raw)
                    if sheet is not None:
                        exclusions = sheet.get("exclusions")
                        if exclusions is None:
                            exclusions = ["risky", "unidentified"]
                        return presets.preview_share(session.model, records(session.data), sheet["values"], exclusions)
                    account, files = live.read_players_zip(raw, session.account)
            except ValueError:
                raise
            except FOLDER_ERRORS:
                raise ValueError("Choose a ZIP of a whole players folder.") from None
            try:
                donor, original = model(files), records(files)
            except FOLDER_ERRORS:
                raise ValueError("This players folder holds COD26 settings the editor cannot read.") from None
            # Values only ever reach the draft. Game-written values, settings of another PC or player
            # and every other byte stay local.
            rows = records(session.data)
            found = specifics.context(rows, original, session.account, account)
            result = presets.preview(session.model, rows, presets.recorded(donor, original), private=True, found=found,
                                     theirs=original)
            carried = {flag for flags in result.get("companions", {}).values() for flag in flags}
            carried.update(paired_tokens(rows, result["values"]))
            left = presets.kept(rows, original, donor, found, carried)
            for scope, names in left.pop("kept").items():
                result["held"][scope] = sorted(set(result["held"][scope]) | set(names))
            result.update(left)
            result["omissions"] = presets.omissions(rows, original, result, files, session.data)
            result["other"] += sum(files[n] != session.data[n] for n in stage.EXTRA)
            result["match"] = dict(pc=found["same_pc"], player=found["same_player"], vendor=found["vendor"])
            return result
        if part in ("restore-preview", "preview_backup"):
            check(isinstance(body, dict) and set(body) == {"archive"}, "Invalid restore preview request.")
            return app.restore_preview(body["archive"])
        if part in ("restore-backup", "restore_backup"):
            check(isinstance(body, dict) and set(body) == {"archive"}, "Invalid restore backup request.")
            return app.restore_backup(body["archive"])
        if part == "archives":
            check(body == {}, "Invalid request.")
            return dict(archives=app.archives())
        if part == "import-downloads":
            check(body == {}, "Invalid request.")
            return dict(files=live.scan_import_downloads(prefer=session.account))
        if part == "backup":
            check(isinstance(body, dict) and set(body) == {"name"}, "Invalid backup request.")
            return app.backup(body["name"])
        if part in ("share", "share-preview"):
            check(isinstance(body, dict) and set(body) in ({"changes"}, {"changes", "exclusions"}, {"preview"}),
                  "Invalid sharing request.")
            exclusions = body.get("exclusions") or []
            check(isinstance(exclusions, list) and all(isinstance(tag, str) for tag in exclusions)
                  and exclusions == sorted(set(exclusions)), "Invalid sharing request.")
            session = app.live_session()
            if "preview" in body:
                _, _, stores = app.verified_draft(session, body["preview"])
            else:
                stores = session.data if body["changes"] is None else assemble(session.data, session.donor,
                                                                               body["changes"])[0]
            share_model = model(stores)
            exclusions = presets.clean_category_exclusions(exclusions, share_model)
            if part == "share-preview":
                return presets.collect_share(share_model, records(stores), exclusions)[1]
            return live.shared_zip(stores, exclusions)
        check(isinstance(body, dict) and set(body) == {"trial"}, "Invalid download request.")
        session, folder = app._trial(body["trial"])
        for _, step in live.verification(session, folder):
            step()
        staged = stage.read_snapshot(folder / "staged.zip")[1]
        if session.live and restore_plan(stage.load_sheet(folder / "plan.json")["request"]):
            return live.players_zip(session, staged, folder / "players")
        return live.players_zip(session, staged) if session.live else presets.backup(staged)

    def act(part, body):
        if part in ("browser-open", "browser-depart"):
            check(isinstance(body, dict) and set(body) == {"page"} and isinstance(body["page"], str)
                  and re.fullmatch(r"[0-9a-f-]{36}", body["page"]), "invalid browser page")
            (presence.opened if part == "browser-open" else presence.departed)(body["page"])
            return {"ok": True}
        if part == "build":
            return app.build(body)
        if isinstance(body, dict):
            if part == "verify" and set(body) == {"changes"}:
                return {"job": app.verify_draft(body["changes"])}
            if part == "swap" and set(body) == {"preview"}:
                return {"job": app.swap_preview(body["preview"])}
            if part == "open" and set(body) == {"active"} and body["active"] is True:
                return app.open_active()
        fields = {"verify": {"trial"}, "open": {"trial"}, "swap": {"trial"}, "account": {"id"},
                  "reveal": {"archive"}, "pins": {"ids", "pinned"},
                  "stars": {"ids", "starred"}}.get(part, set())
        check(isinstance(body, dict) and set(body) == fields, "invalid request")
        if part == "pins":
            return app.pin(body["ids"], body["pinned"])
        if part == "stars":
            return app.star(body["ids"], body["starred"])
        if part == "reveal":
            return app.reveal(body["archive"])
        if part == "verify":
            return {"job": app.verify(body["trial"])}
        if part == "open":
            return app.open(body["trial"])
        if part == "swap":
            return {"job": app.swap(body["trial"])}
        if part == "account":
            return {"job": app.account(body["id"])}
        if part == "reload":
            return {"job": app.start()}
        if part == "switch":
            return {"job": app.switch()}
        return app.shutdown()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def reply(self, status, body=b"", media="application/json"):
            self.send_response(status)
            if media == "application/zip":
                self.send_header("Content-Type", media)
                self.send_header("Content-Disposition", "attachment")
            else:
                self.send_header("Content-Type", media + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; "
                             "frame-ancestors 'none'; form-action 'none'; object-src 'none'; img-src 'self' data:")
            self.end_headers()
            self.wfile.write(body)

        def answer(self, status, obj):
            self.reply(status, stage.canonical(obj).encode())

        def route(self):
            if self.headers.get("Host") == host and self.path.startswith(prefix):
                return self.path[len(prefix):]
            return None

        def do_GET(self):
            part = self.route()
            if part in TYPES:
                file, media = TYPES[part]
                return self.reply(200, (ASSETS / file).read_bytes(), media)
            try:
                if part == "state":
                    return self.reply(200, app.state())
                if part == "startup":
                    return self.answer(200, {"job": app.startup()})
                if part is not None and part.startswith("job/"):
                    job = app.view(part[4:])
                    if job is not None:
                        return self.answer(200, job)
            except live.Busy as e:
                return self.answer(409, {"error": str(e)})
            self.reply(404)

        def do_POST(self):
            part = self.route()
            media = self.headers.get_content_type()
            binary = part == "restore" and media == "application/zip"
            if part not in POSTS or self.headers.get("Origin") != origin or not (binary or media == "application/json"):
                return self.answer(403, {"error": "The editor rejected that request. Restart the editor, "
                                        "then reload this page."})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                check(0 < size <= (live.FOLDER_LIMIT if binary else stage.MAX), "invalid request length")
                raw = self.rfile.read(size)
                request = raw if binary else json.loads(raw, object_pairs_hook=stage.reject_duplicates)
                if part in EXCHANGES:
                    result = exchange(part, request)
                    if isinstance(result, bytes):
                        return self.reply(200, result, "application/zip")
                else:
                    result = act(part, request)
            except live.Busy as e:
                return self.answer(409, {"error": str(e)})
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError, struct.error,
                    zipfile.BadZipFile) as e:
                return self.answer(400, {"error": live.message(e)})
            except OSError as e:
                if part == "build":
                    return self.reply(500, b'{"error":"Cannot save trial. Check the private output folder."}')
                return self.answer(500, {"error": live.message(e)})
            self.answer(200, result)
            if part == "shutdown" and app.stop:
                app.stop()

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    host = "127.0.0.1:" + str(httpd.server_port)
    origin = "http://" + host
    app.stop = lambda: Thread(target=httpd.shutdown, daemon=True).start()
    return httpd, origin + prefix


def serve(app, no_browser=False, notes=()):
    """Serve from a daemon thread so Ctrl+C reaches the main thread on Windows."""
    httpd, url = server(app=app)
    if app.data_root:
        try:
            save_bytes(app.data_root / "editor-url.txt", (url + "\n").encode("ascii"))
        except OSError:
            pass
    worker = Thread(target=httpd.serve_forever, args=(0.2,), daemon=True)
    worker.start()
    try:
        for note in notes:
            print(note, flush=True)
        print(url, flush=True)
        print("Press Ctrl+C to stop, or use Close app in the page.", flush=True)
        app.startup()
        if not no_browser:
            webbrowser.open(url)
        while worker.is_alive():
            worker.join(0.5)
    except KeyboardInterrupt:
        print("Stopping.", flush=True)
        app.settle()
        httpd.shutdown()
    finally:
        httpd.server_close()


def run(data, donor, folder, no_browser=False):
    import live
    folder.mkdir(mode=0o700)
    save_bytes(folder / READING, menu_text(model(data)).encode())
    app = live.App(session=live.Session(data, donor, folder.resolve()))
    serve(app, no_browser, ["Private trials in " + str(folder.resolve())])


def run_live(players=None, data_root=None, no_browser=False, account=None):
    import live
    root = Path(data_root or live.default_root()).resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    app = live.App(data_root=root, players=players, account=account)
    serve(app, no_browser, ["App data in " + str(root)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", help="copied twelve-store ZIP; omit for live mode")
    parser.add_argument("folder", type=Path, nargs="?",
                        help="fresh output directory, or an existing trial with --verify")
    parser.add_argument("--snapshot")
    parser.add_argument("--donor", type=Path)
    parser.add_argument("--donor-snapshot")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--players", type=Path, help="live mode: the players folder that holds s.1.0.cod26.txt")
    parser.add_argument("--data", type=Path, help="live mode: app data folder (default %%LOCALAPPDATA%%\\COD26-Editor)")
    parser.add_argument("--account", help="live mode: numeric account folder to open instead of the most recent")
    args = parser.parse_args()
    if args.archive is None:
        if args.snapshot or args.donor or args.donor_snapshot or args.verify:
            parser.error("--snapshot, --donor and --verify need an archive and folder")
        if args.account is not None and not args.account.isdigit():
            parser.error("--account takes the numeric account folder name")
        return run_live(args.players, args.data, args.no_browser, args.account)
    if args.folder is None:
        parser.error("supply an output folder after the archive")
    if args.players or args.data or args.account:
        parser.error("--players, --data and --account are for live mode (no archive)")
    if args.donor_snapshot and not args.donor:
        parser.error("--donor-snapshot requires --donor")
    data = stage.read_snapshot(args.archive, args.snapshot)[1]
    donor = stage.read_snapshot(args.donor, args.donor_snapshot, profiles_only=True)[1] if args.donor else None
    if args.verify:
        verify(data, donor, args.folder)
        print("Verified staged ZIP, audit and decoded byte ledger.")
        return
    run(data, donor, args.folder, args.no_browser)


if __name__ == "__main__":
    # live.py imports this module by name. Share one copy instead of loading it twice.
    sys.modules.setdefault("menu_editor", sys.modules[__name__])
    main()
