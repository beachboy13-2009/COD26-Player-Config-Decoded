"""Validate the searchable profile views against the archived snapshot. No writes."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json
import re
import csv
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def field_id(name):
    number = 0x811C9DC5
    for byte in name.lower().encode("ascii"):
        number = ((number ^ byte) * 0x01000193) & 0xFFFFFFFF
    return f"{number:08X}"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    archive = ROOT / "player.26.zip"
    digest = (ROOT / "SHA256SUMS").read_text().split()[0]
    check(sha256(archive.read_bytes()).hexdigest() == digest, "Archive checksum mismatch")
    with ZipFile(archive) as packed:
        files = {f.filename: packed.read(f) for f in packed.infolist() if not f.is_dir()}
        check(len(files) == 37, "Unexpected number of members")
        for name, data in files.items():
            check((ROOT / name).read_bytes() == data, f"Expanded member differs: {name}")

    records = json.loads((ROOT / "field-map.json").read_text(encoding="utf-8"))
    with (ROOT / "field-map.csv").open(encoding="utf-8", newline="") as f:
        flat = list(csv.DictReader(f))
    check([{k: str(v) for k, v in row.items()} for row in records] == flat, "Map formats disagree")
    check(len(records) == 953, "Unexpected record count")
    keys = set()
    named = {}
    unresolved = set()
    totals = Counter()
    for store in sorted(set(r["store"] for r in records)):
        src = files["player.26/ACCOUNT/" + store].decode("utf-8").splitlines()
        source_lines = [i for i, line in enumerate(src, 1) if re.match(r"^[^/]+@\d+;\d+;\d+\s*=", line)]
        view = (ROOT / "decoded" / (store + ".txt")).read_text(encoding="utf-8").splitlines()
        shown = [line for line in view if line and not line.startswith("//")]
        entries = [r for r in records if r["store"] == store]
        check(source_lines == [r["line"] for r in entries], f"Missing or reordered entries: {store}")
        check(len(shown) == len(entries), f"Wrong view length: {store}")
        for r, line in zip(entries, shown):
            key = (store, r["id_hex"], r["suffix"])
            check(key not in keys, f"Duplicate: {key}")
            keys.add(key)
            name = r["name"]
            ref, suffix = src[r["line"] - 1].split("@", 1)
            check(suffix.startswith(f"{r['suffix']};{r['descriptor_a']};{r['descriptor_b']} ="), f"Signature mismatch: {key}")
            ident = ref if re.fullmatch("[0-9A-F]{8}", ref) else field_id(ref)
            check(ident == r["id_hex"], f"Source mismatch: {key}")
            check(line == (name or ident) + "@" + suffix, f"Value or name mismatch: {key}")
            if name:
                check(r["name_status"] == "hash_matched" and field_id(name) == ident, f"Invalid name: {key}")
                check(named.setdefault(ident, name).lower() == name.lower(), f"Conflicting labels: {key}")
                totals["named"] += 1
            else:
                check(r["name_status"] == "unresolved", f"Invalid status: {key}")
                unresolved.add(ident)
                totals["unresolved"] += 1
    check(not (unresolved & named.keys()), "A known name is missing in another store")
    print(f"37 archive members and {len(keys)} profile records checked")
    print(f"{totals['named']} named records ({len(named)} IDs), {totals['unresolved']} unresolved ({len(unresolved)} IDs)")


if __name__ == "__main__":
    verify()
