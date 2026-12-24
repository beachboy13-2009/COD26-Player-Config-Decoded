"""Recover selected reviewed settings between two copied COD26 snapshots, offline."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import struct
import zipfile

from stage import (PROFILES, TEXTS, RULES, VERSION, canonical, check, identity, inspect, load_sheet, parse_store,
                   read_snapshot, replacement, save, stage, verify_zip)


def selector(key):
    # The same key can occur in more than one file, section or type.
    return "/".join(map(str, key))


def eligible(data, version=VERSION):
    sheet = inspect(data, version)
    rows = {}
    for name in PROFILES + TEXTS:
        for row in parse_store(name, data[name])[0]:
            key = identity(row)
            check(key not in rows, "duplicate record identity")
            rows[key] = row
    targets = {}
    for entry in sheet["controls"]:
        key = (entry["file"], entry["section"], entry["key"], entry["kind"])
        name = selector(key)
        check(name not in targets and key in rows, "ambiguous selection")
        targets[name] = (entry, rows[key])
    return sheet, targets


def typed(row):
    # Never round a displayed binary float or treat the string "false" as truthy.
    value = row["value"]
    if row["kind"] != "text":
        return value
    kind = row["text_type"]
    if kind == "bool":
        check(value in ("true", "false"), "invalid text boolean")
        return value == "true"
    if kind == "i32":
        return int(value)
    if kind == "f32":
        return float(value)
    check(kind in ("enum", "text"), "unreviewed text type")
    return value


@dataclass(frozen=True)
class Choice:
    before: object
    after: object
    expected_hex: str


def compare(base, donor, version=VERSION):
    """Require an independently eligible rule on both sides and exact encoding both ways."""
    sheet, left = eligible(base, version)
    _, right = eligible(donor, version)
    choices = {}
    rejected = set()
    for name in left.keys() & right.keys():
        _, a = left[name]
        _, b = right[name]
        if a["raw_le"] == b["raw_le"]:
            continue
        try:
            old, new = typed(a), typed(b)
            check(replacement(a, new).hex() == b["raw_le"], "donor representation differs")
            check(replacement(b, old).hex() == a["raw_le"], "base representation differs")
        except (ValueError, OverflowError, struct.error):
            rejected.add(name)
            continue
        choices[name] = Choice(old, new, b["raw_le"])
    return sheet, left, choices, rejected, len(left.keys() ^ right.keys())


def plan(base, donor, picks, version=VERSION):
    """Create a normal stage.py sheet. Require exact forward and reverse sheet replay."""
    check(bool(picks) and len(set(picks)) == len(picks), "select one or more distinct controls")
    sheet, targets, choices, _, _ = compare(base, donor, version)
    for name in picks:
        check(name in choices, "selection missing, unchanged or incompatible. Run list first")
        targets[name][0]["new"] = choices[name].after
    out, report = stage(base, sheet)
    check(len(report["changes"]) == len(picks), "wrong change count")
    reverse, updated = eligible(out, version)
    for name in picks:
        check(name in updated, "control no longer eligible")
        entry, row = updated[name]
        check(row["raw_le"] == choices[name].expected_hex, "donor payload mismatch")
        entry["new"] = choices[name].before
    restored, _ = stage(out, reverse)
    check(restored == base, "reverse sheet failed to restore original stores")
    return sheet, out, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("list", "sheet", "verify"):
        op = commands.add_parser(command)
        op.add_argument("base", type=Path, help="copied ZIP to preserve except for selected controls")
        op.add_argument("donor", type=Path, help="copied ZIP containing the settings to recover")
        for side in ("base", "donor"):
            op.add_argument("--" + side + "-snapshot", choices=("Live", "Dec12", "Input"))
        if command != "list":
            op.add_argument("sheet", type=Path)
            op.add_argument("--take", action="append", required=True, help="one exact selector from list")
        if command == "verify":
            op.add_argument("bundle", type=Path)
    args = parser.parse_args()
    try:
        check(all(p.is_file() and p.suffix.lower() == ".zip" for p in (args.base, args.donor)),
              "supply two copied ZIPs or one ZIP with two snapshot selections")
        _, base = read_snapshot(args.base, args.base_snapshot)
        _, donor = read_snapshot(args.donor, args.donor_snapshot)
        if args.command == "list":
            _, targets, options, rejected, missing = compare(base, donor)
            print(len(options), "recoverable differences,", len(rejected), "incompatible values,",
                  missing, "controls eligible on only one side")
            for name in sorted(options):
                _, row = targets[name]
                rule = RULES[identity(row)]
                print(name, rule["label"], rule["basis"], sep="\t")
            return
        check(args.sheet.suffix.lower() == ".json", "sheet must end in .json")
        version = VERSION
        if args.command == "verify":
            saved = load_sheet(args.sheet)
            check(isinstance(saved, dict), "invalid recovery sheet")
            version = saved.get("format")
        sheet, out, audit = plan(base, donor, args.take, version)
        if args.command == "sheet":
            raw = (json.dumps(sheet, indent=2, allow_nan=False) + "\n").encode()
            save(args.sheet, raw, lambda p: check(load_sheet(p) == sheet, "sheet readback failed"))
        else:
            # Regenerate from both originals and the explicit selection. Do not trust a supplied audit.
            check(canonical(saved) == canonical(sheet), "sheet differs from recovery plan")
            verify_zip(args.bundle, out, audit)
        print(len(args.take), "selected payloads matched. All 12 files restored in memory. Offline only.")
    except (ValueError, KeyError, OSError, TypeError, OverflowError, struct.error, zipfile.BadZipFile) as exc:
        parser.exit(1, "Stopped: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
