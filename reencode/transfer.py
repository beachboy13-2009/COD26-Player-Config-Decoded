"""Copy selected profile settings with no known free-form domain between offline ZIPs."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import struct
import zipfile

from stage import (DONOR_RULES, FILES, PROFILES, check, fingerprint, identity, inspect,
                   parse_store, patch_store, payload, read_snapshot, verify_zip, write_bundle)
from recover import selector


def profiles(data):
    found = {}
    for name in PROFILES:
        records, _ = parse_store(name, data[name])
        for row in records:
            key = identity(row)
            rule = DONOR_RULES.get(key)
            if not rule or (row["A"], row["B"]) != (int(rule["A"]), int(rule["B"])):
                continue
            if row["kind"] == "string" and not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_, ]*", row["value"]):
                continue
            check(payload(row, row["value"]).hex() == row["raw_le"], "payload round trip failed")
            name_key = selector(key)
            check(name_key not in found, "duplicate transfer key")
            found[name_key] = row
    return found


def differences(base, donor):
    # The destination must be a complete supported archive, even with a partial donor.
    check(set(base) == set(FILES), "base requires all twelve stores")
    inspect(base)
    left, right = profiles(base), profiles(donor)
    return {key: (left[key], right[key]) for key in sorted(left.keys() & right.keys())
            if left[key]["raw_le"] != right[key]["raw_le"]}


def transfer(base, donor, picks):
    choices = differences(base, donor)
    check(bool(picks) and len(set(picks)) == len(picks), "choose distinct controls from list")
    check(set(picks) <= choices.keys(), "selection missing, unchanged or incompatible")
    forward, backward = defaultdict(dict), defaultdict(dict)
    for pick in picks:
        a, b = choices[pick]
        key = identity(a)
        check(key == identity(b) and a["tag"] == b["tag"], "incompatible profile type")
        forward[a["file"]][key] = payload(b, b["value"])
        backward[a["file"]][key] = payload(a, a["value"])
    out = dict(base)
    for name, edits in forward.items():
        out[name] = patch_store(name, base[name], edits)
    restored = dict(out)
    final = profiles(out)
    for pick in picks:
        check(pick in final and final[pick]["raw_le"] == choices[pick][1]["raw_le"],
              "different payload after transfer")
    for name, edits in backward.items():
        restored[name] = patch_store(name, out[name], edits)
    check(restored == base, "reverse transfer differs from original")
    report = dict(format="cod26-donor-v1", selections=sorted(picks), reverse_verified=True,
                  source={n: fingerprint(base[n]) for n in FILES},
                  donor_profiles={n: fingerprint(donor[n]) for n in PROFILES},
                  output={n: fingerprint(out[n]) for n in FILES}, game_acceptance="untested")
    return out, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("list", "build", "verify"):
        op = sub.add_parser(command)
        op.add_argument("base", type=Path, help="complete copied ZIP")
        op.add_argument("donor", type=Path, help="copied ZIP with four original profile binaries")
        op.add_argument("--base-snapshot", choices=("Live", "Dec12", "Input"))
        op.add_argument("--donor-snapshot", choices=("Live", "Dec12", "Input", "Oct"))
        if command != "list":
            op.add_argument("bundle", type=Path)
            op.add_argument("--take", required=True, action="append", help="exact selector from list")
    args = parser.parse_args()
    try:
        check(all(p.is_file() and p.suffix.lower() == ".zip" for p in (args.base, args.donor)),
              "expected copied ZIP archives")
        base = read_snapshot(args.base, args.base_snapshot)[1]
        donor = read_snapshot(args.donor, args.donor_snapshot, profiles_only=True)[1]
        if args.command == "list":
            choices = differences(base, donor)
            print(len(choices), "differing controls available for exact transfer")
            for key, (a, _) in choices.items():
                print(key, DONOR_RULES[identity(a)]["label"], sep="\t")
            return
        out, audit = transfer(base, donor, args.take)
        if args.command == "build":
            write_bundle(args.bundle, out, audit)
        else:
            verify_zip(args.bundle, out, audit)
        print(len(args.take), "donor payloads verified. All twelve stores reversible. Offline only.")
    except (ValueError, KeyError, OSError, TypeError, OverflowError, struct.error, zipfile.BadZipFile) as e:
        parser.exit(1, "Stopped: " + str(e) + "\n")


if __name__ == "__main__":
    main()
