"""Validate the searchable profile views against the archived snapshot. No writes."""
import argparse
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json
import re
import read_profile
import csv
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def field_id(name):
    number = 0x811C9DC5
    for byte in name.lower().encode("ascii"):
        number = ((number ^ byte) * 0x01000193) & 0xFFFFFFFF
    return f"{number:08X}"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify_summary(totals):
    """Check the user-facing summary against the maps retained in this checkout."""
    with (ROOT / "data/editor-coverage.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_mode = Counter(r["mode"] for r in rows)
    trials = sum(bool(r["experimental"]) for r in rows)
    named = totals["named"]
    size = named + totals["unresolved"]
    summary = (ROOT / "README.md").read_text(encoding="utf-8")
    for fragment in (f"{named} of {size} binary profile records have a matching name ({named/size:.2%})",
                     f"{totals['unresolved']} open records across {totals['open_ids']} IDs",
                     f"{len(rows)-size} native text assignments", f"combined {len(rows):,} assignments",
                     f"**{by_mode['direct']}**", f"**{by_mode['copy only']}**", f"**{by_mode['read only']}**",
                     f"{trials} experimental controls"):
        check(fragment in summary, "Check README coverage against data/README.md: " + fragment)
    for path in ROOT.rglob("*.md"):
        if not path.relative_to(ROOT).parts[0] in {"docs", "reencode", "decoder", "data", "archive",
                                                    "decoded", "README.md", "CONTRIBUTING.md"}:
            continue
        if (ROOT / "archive/player.26") in path.parents:
            continue
        for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if "://" not in url and not url.startswith("#"):
                check((path.parent / url.split("#")[0]).exists(), f"Broken local link in {path}: {url}")
    print("README coverage and local document paths checked")


def verify_input(path):
    """Compare the editor's runtime model to the reference without exporting any values."""
    import menu_editor
    import stage
    with (ROOT / "data/editor-coverage.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    table = {(r["store"], int(r["section"]), r["key"], r["type"],
              int(r["descriptor_a"]), int(r["descriptor_b"])): r for r in rows}
    expected = {"direct": "EDIT", "copy only": "COPY ONLY", "read only": "READ ONLY"}
    model = menu_editor.model(stage.read_snapshot(path)[1])
    check(len(rows) == len(table) == len(model["controls"]), "Different assignment counts")
    for sid, entry in model["controls"].items():
        sig = tuple(entry[k] for k in ("file", "section", "key", "kind", "a", "b"))
        row = table.pop(sig, None)
        check(row is not None, f"Different profile signature for {sid}")
        check(expected[row["mode"]] == entry["access"], f"Different access for {sid}")
        check(row["experimental"] == entry.get("trial", {}).get("basis", ""), f"Different guide for {sid}")
        pages = sorted(p["rid"] for p in model["pages"] if sid in p["ids"])
        check(pages == sorted(row["menu_rows"].split()), f"Different menu links for {sid}")
    print(f"Runtime editor coverage matches all {len(rows)} reference assignments")


def verify():
    from rebuild import rebuild
    rebuild()
    archive = ROOT / "archive" / "player.26.zip"
    digest = (ROOT / "archive" / "SHA256SUMS").read_text().split()[0]
    check(sha256(archive.read_bytes()).hexdigest() == digest, "Archive checksum mismatch")
    with ZipFile(archive) as packed:
        files = {f.filename: packed.read(f) for f in packed.infolist() if not f.is_dir()}
        check(len(files) == 37, "Unexpected number of members")
        for name, data in files.items():
            check((ROOT / "archive" / name).read_bytes() == data, f"Expanded member differs: {name}")

    records = json.loads((ROOT / "data" / "field-map.json").read_text(encoding="utf-8"))
    with (ROOT / "data" / "field-map.csv").open(encoding="utf-8", newline="") as f:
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
            expected = (name or ident) + "@" + suffix.split(" = ", 1)[0] + f" = <{r['earlier_binary_type']}>"
            check(line == expected, f"Type or name mismatch: {key}")
            if name:
                check(r["name_status"] == "hash_matched" and field_id(name) == ident, f"Invalid name: {key}")
                check(named.setdefault(ident, name).lower() == name.lower(), f"Conflicting labels: {key}")
                totals["named"] += 1
            else:
                check(r["name_status"] == "unresolved", f"Invalid status: {key}")
                unresolved.add(ident)
                totals["unresolved"] += 1
    check(not (unresolved & named.keys()), "A known name is missing in another store")
    names, lookup = read_profile.dictionary()
    splash = {r["id_hex"]: (r["suffix"], r["descriptor_a"], r["descriptor_b"], r["earlier_binary_type"])
              for r in records if r["store"] == "g.cod26.1.0.b"
              and (r["name"] or "").startswith(("splashes_", "callout_splash_"))
              and r["earlier_binary_type"] in ("i32","bool")}
    check(len(splash) >= 25, "Missing splash profile entries")
    historical = []
    for member, data in files.items():
        if re.search(r"g\.cod25.*\.b[01]$", member):
            parsed = read_profile.profile(data, names)
            historical.extend(parsed)
            if re.search(r"g[.]cod25[.]1[.]0[.]b[01]$", member):
                signatures = {r["id_hex"]: (r["suffix"], r["descriptor_a"], r["descriptor_b"], r["kind"])
                              for r in parsed if r["id_hex"] in splash and r["section"] == 1
                              and r["suffix"] == 0}
                check(signatures == splash, f"Legacy splash signatures differ in {member}")
    check(len(historical) == 2000, "COD25 record count differs")
    counts = Counter(r["id_hex"] for r in historical)
    with (ROOT / "data" / "cod25-additional-names.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = row["id_hex"]
            check(field_id(row["name"]) == key and int(row["record_count"]) == counts[key],
                  f"COD25 name or count mismatch: {key}")
    # Check the new source-evidence index without needing access to upstream source files.
    with (ROOT / "data" / "upstream-field-evidence.csv").open(encoding="utf-8", newline="") as f:
        evidence = list(csv.DictReader(f))
    seen = set()
    for row in evidence:
        key = row["id_hex"]
        check(key not in seen and names.get(key, "").lower() == row["profile_name"].lower()
              and field_id(row["profile_name"]) == key, f"Source evidence mismatch: {key}")
        seen.add(key)
        if row["scope"] == "COD26":
            check(key in named, f"COD26 source entry absent: {key}")
        elif row["scope"] == "COD25 only":
            check(key not in named and counts[key] > 0, f"Legacy source entry absent: {key}")
        else:
            check(False, f"Unrecognized source scope: {key}")
        if row["evidence"].startswith("derived device suffix"):
            check(row["profile_name"] in {row["source_identifier"] + suffix
                  for suffix in ("Gpad", "KBM")}, f"Source device family mismatch: {key}")
        elif row["evidence"].startswith("derived mode suffix"):
            check(row["profile_name"] == row["source_identifier"] + "_wz", f"Source mode family mismatch: {key}")
        else:
            check(field_id(row["source_identifier"]) == key, f"Literal source hash mismatch: {key}")
    print(f"{len(evidence)} source evidence rows checked")
    with (ROOT / "data" / "menu-ids.csv").open(encoding="utf-8", newline="") as f:
        catalog = list(csv.DictReader(f))
    for family, state in (("updates", "357A8AA178720C50"), ("callouts", "6C7D5583EF583E9F")):
        check(read_profile.menu_id("", family) == state, f"Invalid prefix for {family}")
    for version in ("COD25", "COD26"):
        for category, prefix in (("favorites", "favoritesettings"), ("presets", "settingspresets")):
            selected = [r for r in catalog if r["version"] == version and r["store"] == category]
            check(len({r["offset"] for r in selected}) == len(selected), "Duplicate slot")
            for row in selected:
                key = row["id_hex"]
                check(row["namespace"] == "menu" and row["token"] and row["status"] == "name_match",
                      f"Missing full menu name: {key}")
                check(read_profile.menu_id(row["token"]) == key, f"Menu ID mismatch: {key}")
            if version == "COD25":
                raw = files[f"player.26/ACCOUNT/{prefix}.cod25.2.cdb"]
                actual = [r for r in read_profile.menu(raw, lookup) if r["status"] != "empty"]
                check(len(actual) == len(selected), f"COD25 {category} length")
                for a, b in zip(actual, selected):
                    for col in ("offset", "block", "slot", "id_hex", "code", "status", "token", "namespace"):
                        check(str(a.get(col, "")) == b[col], f"COD25 {category} column mismatch: {col}")
            else:
                check(len(selected) == (28 if category == "favorites" else 63), "COD26 catalog length")
    # Validate the literal source-reference directory against the public ID maps.
    by_menu = {}
    for row in catalog:
        by_menu.setdefault(row["id_hex"], []).append(row)
    with (ROOT / "data" / "menu-profile-evidence.csv").open(encoding="utf-8", newline="") as f:
        associations = list(csv.DictReader(f))
    for row in associations:
        key = row["profile_id"]
        check(field_id(row["source_identifier"]) == key, f"Menu/profile source hash mismatch: {key}")
        entries = by_menu.get(row["menu_id"], [])
        check(row["catalog_versions"] == ";".join(sorted({r["version"] for r in entries})),
              f"Source catalog mismatch: {row['menu_id']}")
        check(not row["menu_token"] or any(r["token"] == row["menu_token"] for r in entries),
              f"Source menu token mismatch: {row['menu_id']}")
        scope = "COD26" if key in named else "COD25 only" if key in names else "not mapped in supplied profiles"
        check(row["profile_scope"] == scope, f"Source profile scope mismatch: {key}")
    print(f"{len(associations)} menu-to-profile source association rows checked")
    print(f"{len(historical)} COD25 records and {len(catalog)} menu directory rows checked")
    totals["open_ids"] = len(unresolved)
    verify_summary(totals)
    print(f"37 archive members and {len(keys)} profile records checked")
    print(f"{totals['named']} named records ({len(named)} IDs), {totals['unresolved']} unresolved ({len(unresolved)} IDs)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-zip", type=Path, help="also compare one copied ZIP with the reference layout")
    args = parser.parse_args()
    verify()
    if args.input_zip:
        verify_input(args.input_zip)
