"""Offline candidate-only cross-match of public name dictionaries and local reference text.

Example:
    python tools/scan_reference_names.py /path/to/HashIndex/hashes/global/bo7.csv
    python tools/scan_reference_names.py --lua-root /path/to/bo7-source/src-2025-11-10/luafile/ui/utils /path/to/HashIndex/hashes

CSV is printed to stdout. No input, profile or repository file is changed.
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from read_profile import ROOT, SEEDS

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
HEX = re.compile(r"(?:0x)?([a-fA-F0-9]{1,16})\Z")
LUA_HASH = re.compile(r"\bhash_([0-9a-fA-F]{1,16})\b")
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
MASK63 = (1 << 63) - 1
MASK60 = (1 << 60) - 1
COLUMNS = ["target_kind", "target_id", "candidate", "method", "source", "line", "dictionary_id"]


def fnv(data, seed, prime, mask):
    for b in data:
        seed = ((seed ^ b) * prime) & mask
    return seed


def fields():
    with (ROOT / "field-map.csv").open(encoding="utf-8", newline="") as f:
        return {int(r["id_hex"], 16) for r in csv.DictReader(f) if not r["name"]}


def menus():
    with (ROOT / "menu-ids.csv").open(encoding="utf-8", newline="") as f:
        return {int(r["id_hex"], 16) for r in csv.DictReader(f) if
                r["status"] != "name_match" and r["status"] != "unclassified_word"}


def paths(inputs, suffixes):
    for p in inputs:
        if p.is_file():
            yield p
        elif p.is_dir():
            yield from (x for x in sorted(p.rglob("*")) if x.is_file() and x.suffix.lower() in suffixes)
        else:
            raise FileNotFoundError(p)


def source_tokens(path):
    with path.open(encoding="utf-8-sig", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            for tok in set(WORD.findall(line)):
                if not tok.startswith("hash_"):
                    yield lineno, tok, None


def dictionary_tokens(path):
    if path.suffix.lower() != ".csv":
        with path.open(encoding="utf-8-sig", errors="replace") as f:
            for lineno, line in enumerate(f, 1):
                if line.strip():
                    yield lineno, line.strip(), None
        return
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 2:
                continue
            m = HEX.fullmatch(row[0].strip())
            if m:
                yield reader.line_num, row[1].strip(), int(m[1], 16)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dictionaries", nargs="*", type=Path, help="Hash,name CSV or one-name-per-line plain text, or directories")
    parser.add_argument("--lua-root", action="append", type=Path, default=[],
                        help="Lua files or directories in an already downloaded public source tree")
    parser.add_argument("--masked60", action="store_true", help="Report 60-bit dictionary matches as ambiguous candidates")
    args = parser.parse_args()
    if not args.dictionaries and not args.lua_root:
        parser.error("provide dictionaries or --lua-root")
    profile = fields()
    menu = menus()
    lua_files = list(paths(args.lua_root, {".lua"}))
    lua_targets = set()
    for p in lua_files:
        with p.open(encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                lua_targets.update(int(x, 16) & MASK63 for x in LUA_HASH.findall(line))
    raw_targets = defaultdict(list)
    masked_targets = defaultdict(list)
    for kind, ids in (("menu", menu), ("lua", lua_targets)):
        for key in ids:
            raw_targets[key].append((kind, key))
            masked_targets[key & MASK60].append((kind, key))

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(COLUMNS)
    seen = set()
    counts = defaultdict(int)

    def emit(kind, key, name, method, src, line, raw):
        signature = (kind, key, name, method, str(src))
        if signature in seen:
            return
        seen.add(signature)
        counts[kind] += 1
        writer.writerow([kind, f"{key:08X}" if kind == "profile" else f"{key:016X}",
                         name, method, str(src), line, "" if raw is None else f"{raw:016X}"])

    def evaluate(name, raw, p, line, source):
        if not name or len(name) > 512 or not name.isascii():
            return
        if raw is not None:
            low = raw & MASK63
            for kind, key in raw_targets.get(low, ()):
                emit(kind, key, name, "dictionary_hash_63" if raw != low else "dictionary_hash_exact", p, line, raw)
            if args.masked60:
                for kind, key in masked_targets.get(raw & MASK60, ()):
                    if key != low:
                        emit(kind, key, name, "dictionary_hash_low60_ambiguous", p, line, raw)
        # Exact identifiers, path leaf, and simple snake-case conversion only.
        leaf = re.split(r"[/\\]", name)[-1]
        variants = {name: "full_name"}
        if leaf != name:
            variants[leaf] = "leaf"
            if "." in leaf:
                variants[leaf.rsplit(".", 1)[0]] = "leaf_without_extension"
        if IDENT.fullmatch(name):
            snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
            if snake != name:
                variants[snake.lower()] = "snake_case"
            if source:
                for suffix in ("Gpad", "KBM", "Gamepad", "Touch", "_mp", "_sp", "_zm", "_wz", "_ob", "_br"):
                    variants[name + suffix] = "device_or_mode_suffix"
        for candidate, method in variants.items():
            if not IDENT.fullmatch(candidate):
                continue
            data = candidate.lower().encode("ascii")
            key = fnv(data, 0x811C9DC5, 0x01000193, 0xFFFFFFFF)
            if key in profile:
                emit("profile", key, candidate, "fnv32_" + method, p, line, raw)
            # Compare observed menu seeds. Suffix-only matches are explicitly labeled.
            for namespace, seed in SEEDS.items():
                key = fnv(data, seed, 1099511628211, MASK63)
                if key in menu:
                    emit("menu", key, candidate, "seed_" + namespace + "_" + method, p, line, raw)

    print(f"Targets: {len(profile)} profile IDs; {len(menu)} open/partial menu IDs; {len(lua_targets)} Lua hashes", file=sys.stderr)
    for p in paths(args.dictionaries, {".csv", ".txt"}):
        n = 0
        for line, name, raw in dictionary_tokens(p):
            evaluate(name, raw, p, line, False)
            n += 1
        print(f"{p}: {n} dictionary rows", file=sys.stderr)
    for p in lua_files:
        n = 0
        for line, name, raw in source_tokens(p):
            evaluate(name, raw, p, line, True)
            n += 1
        print(f"{p}: {n} source tokens", file=sys.stderr)
    print("Candidate rows: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())), file=sys.stderr)


if __name__ == "__main__":
    main()
