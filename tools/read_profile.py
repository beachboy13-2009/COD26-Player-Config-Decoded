"""Read COD25/26 profile binaries or favorite/preset stores. Only prints to stdout."""
from pathlib import Path
import argparse
import csv
import json
import math
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1] / "data"
LAYOUTS = {
    "COD26": (1020, ((38, 6), (93, 27), (338, 30), (612, 25), (838, 10), (929, 10))),
    "COD25": (1543, ((38, 5), (84, 15), (311, 10), (402, 39), (754, 42), (1135, 25), (1361, 10), (1452, 10))),
}
PREFIXES = {"menu": "", "updates": "splashes_update_category_", "callouts": "splashes_callout_category_"}


def menu_id(token, namespace="menu"):
    token = PREFIXES[namespace] + token
    h = 0x1C3DF88F34CD8249
    for b in token.lower().encode("ascii"):
        h = ((h ^ b) * 1099511628211) & 0x7FFFFFFFFFFFFFFF
    return f"{h:016X}"


# Preserve the scanner API for callers using the original suffix groups.
SEEDS = {group: int(menu_id("", group), 16) for group in PREFIXES}


def need(valid, message):
    if not valid:
        raise ValueError(message)


def value(tag, data):
    if tag == 1:
        need(data in (b"\x00", b"\x01"), "invalid boolean")
        return "bool", bool(data[0])
    if tag in (3, 6, 7, 8):
        name, fmt = {3: ("u8", "B"), 6: ("i32", "i"), 7: ("word32", "I"), 8: ("f32", "f")}[tag]
        number, = struct.unpack("<" + fmt, data)
        need(math.isfinite(number), "non-finite scalar")
        return name, number
    if tag == 9:
        need(data.endswith(b"\x00"), "unterminated string")
        return "string", data[:-1].decode("latin1")
    return f"opaque{len(data)}", data.hex()


def profile(data, names):
    pos = section = 0
    records = []
    while pos < len(data):
        need(data[pos] == 1, f"expected binary profile marker at byte {pos}")
        section += 1
        pos += 1
        while True:
            need(pos + 4 <= len(data), "missing section terminator")
            if data[pos:pos + 4] == bytes(4):
                pos += 4
                break
            need(pos + 11 <= len(data), "truncated record header")
            key, suffix, a, b, tag, size = struct.unpack_from("<IBHHBB", data, pos)
            end = pos + 11 + size
            need(size > 0 and end <= len(data), f"invalid payload at byte {pos}")
            kind, v = value(tag, data[pos + 11:end])
            h = f"{key:08X}"
            records.append(dict(section=section, offset=pos, id_hex=h, name=names.get(h),
                                suffix=suffix, descriptor_a=a, descriptor_b=b,
                                tag=tag, kind=kind, value=v))
            pos = end
    need(records, "no profile records")
    return records


def menu(data, lookup):
    need(len(data) >= 38 and data[:4] == b"lddc", "invalid CDB header")
    version, size, checksum = struct.unpack_from("<III", data, 4)
    need(version == 2 and size == len(data) - 16, "unexpected CDB version or length")
    need(zlib.crc32(data[16:]) == checksum, "CDB checksum mismatch")
    schemas = {
        bytes.fromhex("76730834230e5689a8c0da"): ("favorites", 519, ((38, 60),)),
        bytes.fromhex("7673083d70bbe2108cb3f1"): ("presets", *LAYOUTS["COD26"]),
        bytes.fromhex("7673087ca7d9a00de6c765"): ("presets", *LAYOUTS["COD25"]),
    }
    need(data[16:27] in schemas, "unsupported CDB family or layout")
    family, expected_size, blocks = schemas[data[16:27]]
    need(len(data) == expected_size, "unexpected CDB layout length")
    result = []
    for i, (start, count) in enumerate(blocks, 1):
        for j in range(count):
            pos = start + j * (8 if family == "favorites" else 9)
            key, = struct.unpack_from("<Q", data, pos)
            h = f"{key:016X}"
            status = "empty" if not key else "unresolved"
            if key == 1:
                status = "unclassified_word"
            row = dict(store=family, block=i if family == "presets" else 0,
                       slot=j + 1, offset=pos, id_hex=h, status=status)
            if h in lookup:
                row.update(lookup[h])
            if family == "presets":
                row["code"] = data[pos + 8]
            result.append(row)
    return result


def dictionary():
    names = {r["id_hex"]: r["name"] for r in json.loads(
        (ROOT / "field-map.json").read_text(encoding="utf-8")) if r["name"]}
    with (ROOT / "cod25-additional-names.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            names.setdefault(row["id_hex"], row["name"])
    lookup = {}
    with (ROOT / "menu-ids.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["token"]:
                need(menu_id(row["token"], row["namespace"]) == row["id_hex"], "menu ID mismatch")
                lookup[row["id_hex"]] = {k: row[k] for k in ("namespace", "token", "status")}
    return names, lookup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Offline binary profile, favorites or presets file")
    parser.add_argument("--json", action="store_true", help="Print complete records as JSON")
    args = parser.parse_args()
    names, lookup = dictionary()
    with args.file.open("rb") as f:
        data = f.read(1048577)
    need(0 < len(data) <= 1048576, "empty or oversized file")
    if data.startswith(b"lddc"):
        records = menu(data, lookup)
    else:
        records = profile(data, names)
    if args.json:
        print(json.dumps(records, indent=2))
        return
    for r in records:
        if "store" in r:
            label = r.get("token", r["status"])
            if r.get("namespace"):
                label = r["namespace"] + "/" + label
            code = f" code={r['code']}" if "code" in r else ""
            print(f"{r['block']}.{r['slot']:02d} {r['id_hex']} {label}{code}")
        else:
            v = json.dumps(r["value"])
            if r["kind"] == "f32":
                v = format(r["value"], ".9g")
            print(f"{r['name'] or r['id_hex']}@{r['suffix']};{r['descriptor_a']};{r['descriptor_b']} = {v} // {r['id_hex']} {r['kind']}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error) as exc:
        sys.exit(f"Cannot read file: {exc}")
