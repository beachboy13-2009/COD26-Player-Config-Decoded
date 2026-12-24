"""Opt-in offline scalar trials. No extension to the standard edit or donor catalogs."""
import csv
from decimal import Decimal, InvalidOperation
import math
from pathlib import Path
import struct

import stage
from decode import check
from identifiers import lookup
from menu_paths import signature
from option_registry import BY_ID
from player_text import typed

MAIN = "g.cod26.1.0.b"
TAGS = {"f32": ("0x08", 4), "i32": ("0x06", 4), "bool": ("0x01", 1)}
# Linked in historical menu actions. Only the explicitly requested IDs are written.
PAIRS = (("68C5EF59", "7CB39C17"), ("3EE8D0D9", "106B7D09"),
         ("61B1BFE2", "8E0FDC5E"), ("7807F632", "084E1D42"), ("FEA83719", "C5899DFD"))
SIBLING = {x: y for a, b in PAIRS for x, y in ((a, b), (b, a))}
# UI = stored value * factor. See EXPERIMENTAL.md for the token-level sources.
FACTORS = {
    100: ("8EAF5B13", "D72CD185", "72EB9C13", "B234EA85", "BB399740", "17279162"),
    10: ("FC537D8A", "8554DCBC", "1FD0468A", "EE383DBC"),
    20: ("EF81447C",), 2: ("3EE8D0D9", "61B1BFE2"),
    400: ("7807F632",), 300: ("FEA83719",),
}
SCALE = {key: scale for scale, keys in FACTORS.items() for key in keys}
SOURCE = {b: a for a, b in PAIRS}
NOTES = {
    "4D934C4D": "Candidate name. No slider or scale established.",
    "EAE62352": "Candidate name. Angle units and limits are unknown.",
    "123E1F55": "Integer only. Zero reverted in a player trial. The @2 token stayed unchanged. No confirmed duration list.",
    "68573C1D": "Integer only. Zero reverted in a player trial. The @2 token stayed unchanged. UI indices are not durations.",
    "08795F01": "An older touch menu suggests a lower limit of 30. Its upper bound is unreliable.",
    "34A5A7BB": "A prior mouse label conflicts with this camera name. No confirmed limits.",
}


def guide(row, rank):
    key, kind = row["key"], row["kind"]
    uid = key[:8]
    source = SOURCE.get(uid, uid)
    scale = SCALE.get(source, 1)
    g = dict(group=row["group"], rank=rank, scale=scale, basis="Raw only",
             note=NOTES.get(uid, "No supported range. Enter stored units."))
    if uid in SIBLING:
        g["paired"] = SIBLING[uid] + "@0"
    options = [o for o in BY_ID.get(source, []) if o["source"] == "registry_oct"]
    if kind == "bool":
        g.update(basis="Boolean", note="Two stored states. The gameplay effect is unverified.")
    elif uid == "49979C29":
        g.update(basis="Historical choices", choices=["0.3", "0.49", "0.7"],
                 note="Two values are explicit in BO7. A matching older menu supplies the third.")
    elif uid == "A3C1877A":
        option, = options
        check(option["numeric_keys"]["fd2c"] == "-10" and option["numeric_keys"]["4912"] == "10"
              and option["default_step"] == "10", "weapon FOV declaration changed")
        g.update(basis="Inferred choices", choices=["-10", "0", "10"], token=option["token"],
                 note="Three steps from the Weapon FOV declaration. No label order assumed.")
    elif scale in (400, 300):
        g.update(basis="Older menu estimate", note="BO7 supplies the conversion. Slider endpoints come from older UI data.",
                 bounds=[0.1 / scale, (2 if scale == 400 else 2.5) / scale, 0.1 / scale])
    elif options and options[0]["widget"] == "SliderBarWithEditBox":
        option, = options
        params = option["numeric_keys"]
        units = [float(params["fd2c"]), float(params["4912"]), float(option["default_step"])]
        g.update(basis="Inferred range", bounds=[v / scale for v in units], token=option["token"],
                 note="Historical menu bounds and step, expressed in stored units.", limit=True)
    elif uid in ("E48A0995", "9850A44B", "BBCDCF4C", "403318CB", "DBE38AF7", "4EC7915B"):
        g.update(basis="Related controls", bounds=[0.1, 4, 0.05],
                 note="Slider guide from parallel stick or ADS controls. This field has a different descriptor.")
    elif uid == "521F5D27":
        g.update(basis="Older menu estimate", bounds=[0.1, 1, 0.001],
                 note="Older vertical touch slider. No current declaration found.")
    return g


def load():
    catalog = {}
    with Path(__file__).with_name("experimental.tsv").open(encoding="utf-8", newline="") as f:
        for rank, r in enumerate(csv.DictReader(f, delimiter="\t")):
            sig = MAIN, 1, r["key"], r["kind"], int(r["A"]), int(r["B"])
            entry = lookup(*sig[:4])
            check(entry and entry["name"] == r["label"] and r["kind"] in TAGS and sig not in catalog
                  and sig[:4] not in stage.RULES, "invalid experimental signature " + r["key"])
            catalog[sig] = guide(r, rank)
    return catalog


CATALOG = load()


def match(row):
    spec = CATALOG.get(signature(row))
    if spec and (row.get("tag"), len(bytes.fromhex(row["raw_le"]))) == TAGS[row["kind"]]:
        return spec


def encode(row, raw, spec):
    key, kind = row["key"], row["kind"]
    check(isinstance(raw, str) and 0 < len(raw) <= 64, "enter a value for " + key)
    value = typed(kind, raw)
    if kind != "bool":
        check(math.isfinite(value), "non-finite value for " + key)
        if spec.get("limit"):
            lo, hi, _ = spec["bounds"]
            check(lo <= value <= hi, f"{key} needs a stored value between {lo:g} and {hi:g}")
        if "choices" in spec:
            check(value in map(float, spec["choices"]), "unlisted choice for " + key)
        if kind == "i32":
            check(0 <= value <= 2147483647, "use a nonnegative i32 delay for " + key)
        elif key not in ("A3C1877A@0", "EAE62352@0", "34A5A7BB@0"):
            check(value >= 0, "use a nonnegative trial value for " + key)
    try:
        encoded = stage.payload(row, value)
    except OverflowError as error:
        raise ValueError("value exceeds storage precision for " + key) from error
    if kind == "f32":
        stored = struct.unpack("<f", encoded)[0]
        try:
            check(math.isfinite(stored) and (stored != 0 or Decimal(raw).is_zero()),
                  "value overflows or rounds to zero for " + key)
        except InvalidOperation as error:
            raise ValueError("invalid decimal for " + key) from error
    check(encoded != bytes.fromhex(row["raw_le"]), "no stored change for " + key)
    return encoded


def apply(data, records, requested):
    updates, audit = {}, []
    for sid, raw in requested.items():
        row = records.get(sid)
        spec = match(row) if row else None
        check(spec is not None, "unsupported experimental signature")
        updates[stage.identity(row)] = encode(row, raw, spec)
        audit.append(dict(id=sid, requested=raw, basis=spec["basis"], paired=spec.get("paired")))
    changed = stage.patch_store(MAIN, data[MAIN], updates)
    return {**data, MAIN: changed}, dict(controls=sorted(audit, key=lambda c: c["id"]),
                                        scope="offline only", game_acceptance="untested")
