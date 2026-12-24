"""Manual COD26 text views. Only reads an offline archive and builds fresh trials."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
import zipfile

from stage import (FILES, MAX, PROFILES, TEXTS, canonical, check, fingerprint, identity,
                   inspect, load_sheet, parse_store, read_snapshot, replacement, save,
                   stage, verify_zip, write_bundle)
from reference import classify, export
from read_player import val
from transfer import profiles
from recover import selector
from validate_export import validate


def view(name):
    return Path("ACCOUNT" if name.startswith("g.") else ".") / (name + ".txt" if name in PROFILES else name)


def source(path):
    check(path.is_file() and path.suffix.lower() == ".zip", "expected copied ZIP")
    with zipfile.ZipFile(path) as bundle:
        check(Counter(bundle.namelist()) == Counter(FILES),
              "supply exactly the twelve original COD26 basenames at the ZIP root")
    return read_snapshot(path)[1]


def render(data):
    """Rebuild the template and editable line boundaries from trusted source bytes."""
    sheet = inspect(data)
    direct = {(e["file"], e["section"], e["key"], e["kind"]): e for e in sheet["controls"]}
    check(len(direct) == len(sheet["controls"]), "ambiguous controls")
    donor = profiles(data)
    views = {}
    slots = {}
    for name in PROFILES + TEXTS:
        path = view(name)
        binary = name in PROFILES
        lines = (["// Offline view of " + name, "// Edit only values marked EDIT. Keep comments intact."]
                 if binary else data[name].decode("utf-8-sig").splitlines())
        inserted = 0
        for row in parse_store(name, data[name])[0]:
            key = identity(row)
            entry = direct.get(key)
            if binary:
                classify(row)
                label = row["name"] if row["identifier_match"] else row["key"].split("@")[0]
                access = "COPY ONLY" if selector(key) in donor else "READ ONLY"
                if entry:
                    label = entry["label"]
                    access = "EDIT | " + entry["basis"] + " | " + entry["domain"]
                prefix = f'{label}@{row["scope"]};{row["A"]};{row["B"]} = '
                value = entry["current"] if entry else val(row)
                check(not value or value.splitlines() == [value], "multiline profile value")
                lines.extend(["", f'// {access} | section {key[1]} | {key[2]} | {key[3]}', prefix + value])
                index, suffix = len(lines) - 1, ""
            else:
                index = row["line"] - 1 + inserted
                tag = f'EDIT | {entry["basis"]} | {key[3]}' if entry else "READ ONLY"
                lines.insert(index, "// " + tag)
                index += 1
                inserted += 1
                if not entry:
                    continue
                lhs, sep, rhs = lines[index].partition(" = ")
                prefix = lhs + sep
                check(sep and rhs.startswith(row["value"]), "unrecognized native assignment")
                suffix = rhs[len(row["value"]):]
            if entry:
                check((path, index) not in slots, "duplicate editable row")
                slots[path, index] = (prefix, suffix, entry, row)
        views[path] = lines
    check(len(slots) == len(direct), "missing edit targets")
    return views, slots, sheet


def typed(kind, value):
    if kind == "bool":
        check(value in ("true", "false"), "use true or false")
        return value == "true"
    if kind == "i32":
        check(re.fullmatch(r"-?[0-9]+", value), "expected integer")
        return int(value)
    if kind == "f32":
        check(re.fullmatch(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", value),
              "expected decimal number")
        return float(value)
    check(kind in ("enum", "string", "text"), "unsupported type")
    return value


def compile_views(work):
    data = source(work / "baseline.zip")
    views, slots, sheet = render(data)
    check(canonical(load_sheet(work / "baseline.json")) == canonical(sheet),
          "baseline or editor changed. Create a fresh workspace")
    root = work / "player.26"
    check(root.is_dir() and not root.is_symlink(), "invalid player.26")
    found = set()
    for p in root.rglob("*"):
        check(not p.is_symlink(), "unexpected link in player.26")
        if not p.is_dir():
            found.add(p.relative_to(root))
    check(found == set(views), "unexpected or missing files in player.26")
    for path, original in views.items():
        f = root / path
        check(f.stat().st_size <= MAX * 8, "oversize text view")
        current = f.read_text(encoding="utf-8-sig").splitlines()
        check(len(current) == len(original), f"{path} line count changed")
        for i, (before, after) in enumerate(zip(original, current)):
            if before == after:
                continue
            context = f"{path} line {i+1} "
            check((path, i) in slots, context + "read-only text changed")
            prefix, suffix, entry, row = slots[path, i]
            # A blank value is allowed only where the reviewed list includes it.
            check(after.startswith(prefix) and after.endswith(suffix) and len(after) >= len(prefix)+len(suffix),
                  context + "edit only the value")
            value = after[len(prefix):len(after)-len(suffix)]
            try:
                v = typed(entry["kind"], value)
                encoded = replacement(row, v)
                check(encoded.hex() != row["raw_le"], "no stored change. Restore the original spelling")
            except (ValueError, OverflowError, struct.error) as exc:
                raise ValueError(context + str(exc)) from exc
            entry["new"] = v
    out, report = stage(data, sheet)
    return sheet, out, report


def save_bytes(path, raw):
    save(path, raw, lambda p: check(p.read_bytes() == raw, "readback failed"))


def trial(work, folder, create):
    check(not folder.resolve().is_relative_to((work / "player.26").resolve()),
          "place trials outside player.26")
    sheet, out, report = compile_views(work)
    plan, bundle, decoded = folder / "edits.json", folder / "staged.zip", folder / "readback"
    if create:
        folder.mkdir(mode=0o700)
        save_bytes(plan, (json.dumps(sheet, indent=2, allow_nan=False) + "\n").encode())
        write_bundle(bundle, out, report)
        export(bundle, decoded)
    check(canonical(load_sheet(plan)) == canonical(sheet), "edited text differs from the trial")
    verify_zip(bundle, out, report)
    count, _ = validate(bundle, decoded)
    check(count == len(FILES), "incomplete readback")
    return report


def init(archive, work):
    original = source(archive)
    views, slots, sheet = render(original)
    work.mkdir(mode=0o700)
    baseline = work / "baseline.zip"
    save_bytes(baseline, archive.read_bytes())
    check(source(baseline) == original, "source changed during capture")
    save_bytes(work / "baseline.json", (json.dumps(sheet, indent=2) + "\n").encode())
    root = work / "player.26"
    (root / "ACCOUNT").mkdir(parents=True, mode=0o700)
    for path, lines in views.items():
        save_bytes(root / path, ("\n".join(lines) + "\n").encode())
    report = trial(work, work / "control", True)
    check(not report["changes"] and report["source"] == report["output"] and
          report["source"] == {n: fingerprint(original[n]) for n in FILES}, "unchanged trial failed")
    print("Verified identical bytes in all 12 stores.")
    print(len(slots), "direct settings,", sum(e["file"] in PROFILES for e in sheet["controls"]),
          "in binary stores.", len(profiles(original)), "additional copy-only settings.")
    print("Edit under", root)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    p.add_argument("archive", type=Path)
    p.add_argument("work", type=Path)
    for op in ("build", "verify"):
        p = sub.add_parser(op)
        p.add_argument("work", type=Path)
        p.add_argument("trial", type=Path)
    args = ap.parse_args()
    try:
        if args.command == "init":
            init(args.archive, args.work)
        else:
            report = trial(args.work, args.trial, args.command == "build")
            for change in report["changes"]:
                print(change["file"], change["section"], change["key"], change["kind"],
                      change["before"], "->", change["stored"])
            print(len(report["changes"]), "changes. Verified all 12 members. Offline only.")
    except (ValueError, KeyError, OSError, TypeError, OverflowError, struct.error, zipfile.BadZipFile) as e:
        ap.exit(1, "Stopped: " + str(e) + "\n")


if __name__ == "__main__":
    main()
