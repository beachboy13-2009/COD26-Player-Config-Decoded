"""Menu settings carried from another config into a draft, and the twelve-store ZIP of offline sessions."""
from collections import Counter
from io import BytesIO
import re
import struct
import zipfile

import branches
import stage
import specifics
from decode import check
from menu_paths import signature
from standard import PAGES
from player_text import typed
from transfer import transfer

BLOCKED = {"candidate", "none", "shared"}
ZIP_LIMIT = len(stage.FILES) * stage.MAX + 65536


def catalog():
    """Pin a slot to its full schema. A missing variant never renumbers a sibling. The MW4 relinks
    in standard.py and the standard extra rows only add slots, so older shares still resolve."""
    result = {}
    ordered = sorted(PAGES.values(), key=lambda entry: not entry[0]["rid"].startswith("S"))
    for page, links in ordered:
        rid = page["rid"]
        if not (rid.startswith("S") or rid in branches.STANDARD) or page["evidence"] in BLOCKED:
            continue
        category = page["section"] if page["tab"] == "Quick Settings" else page["tab"]
        for sig in links:
            if sig not in result:
                token = rid + "-" + stage.fingerprint(stage.canonical(sig).encode())[:16]
                result[sig] = dict(slot=token, categories=[], label=branches.MW4.get(rid, page["label"]))
            if category not in result[sig]["categories"]:
                result[sig]["categories"].append(category)
    check(len({v["slot"] for v in result.values()}) == len(result), "duplicate portable setting")
    return result


SLOTS = catalog()
LABELS = {info["slot"]: info["label"] for info in SLOTS.values()}


def portable(row, direct, copy=False):
    # Only reviewed menu fields. Skip device text, unplaced records, experimental inputs and
    # values the game writes itself.
    info = SLOTS.get(signature(row))
    if not info or specifics.scope(row) == "game":
        return None
    if copy and stage.identity(row) in stage.DONOR_RULES:
        return info
    if direct and (direct["kind"] in {"bool", "i32", "f32", "enum", "string"}
                   or direct["kind"] == "text" and direct["domain"].startswith("one of ")):
        return info


def backup(data):
    """A private, reusable twelve-store ZIP. Only the selected account's config."""
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
        for name in stage.FILES:
            z.writestr(name, data[name])
    raw = stream.getvalue()
    check(read_backup(raw) == data, "Backup verification failed.")
    return raw


def read_backup(raw):
    check(0 < len(raw) <= ZIP_LIMIT, "Invalid backup size.")
    with zipfile.ZipFile(BytesIO(raw)) as z:
        check(Counter(z.namelist()) == Counter(stage.FILES), "Choose a twelve-file COD26 backup.")
        check(all(0 < f.file_size <= stage.MAX and not f.flag_bits & 1 and
                  f.compress_type in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED)
                  for f in z.infolist()), "Unsupported backup member.")
        return {n: z.read(n) for n in stage.FILES}


def slots(model):
    return {c["portable"]["slot"]: (sid, c) for sid, c in model["controls"].items()
            if c.get("portable")}


def encoded(row, raw):
    # A blank passes only where the reviewed list includes it, such as the Audio Mix default.
    check(isinstance(raw, str) and len(raw) <= 255, "Invalid setting value.")
    return stage.replacement(row, typed(stage.identity(row)[3], raw))


def donor_record(row):
    """One reviewed menu record. Never embed a whole store, path or arbitrary text."""
    ident = stage.identity(row)
    check(signature(row) in SLOTS and ident in stage.DONOR_RULES and ident[1] == 1,
          "Unsupported saved choice.")
    check(row["kind"] != "string" or re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,63}",row["value"]),
          "Unsupported menu token.")
    uid, scope = row["key"].split("@")
    payload = bytes.fromhex(row["raw_le"])
    return {"choice": (struct.pack("<IBHHBB",int(uid,16),int(scope),row["A"],row["B"],
                                   int(row["tag"], 16),len(payload)) + payload).hex()}


def donor_value(target, entry):
    """Independently parse and compare exactly one donor record, including its wire type."""
    check(isinstance(entry,dict) and set(entry) == {"choice"} and isinstance(entry["choice"],str)
          and 24 <= len(entry["choice"]) <= 152, "Invalid saved choice.")
    raw = bytes.fromhex(entry["choice"])
    rows, sections = stage.parse_store(target["file"], b"\x01" + raw + bytes(4))
    check(len(rows) == sections == 1 and signature(rows[0]) == signature(target)
          and rows[0]["tag"] == target["tag"] and donor_record(rows[0]) == entry,
          "Incompatible saved choice.")
    return rows[0]


def apply_choices(data, rows, entries):
    # The normal donor verifier owns eligibility, payload comparison and reverse checks.
    check(isinstance(entries,dict) and entries and entries.keys() <= rows.keys(),
          "Invalid saved choice selection.")
    parts = {n:bytearray(b"\x01") for n in stage.PROFILES}
    for sid, entry in sorted(entries.items()):
        row = donor_value(rows[sid],entry)
        parts[row["file"]].extend(bytes.fromhex(entry["choice"]))
    # Profiles without any selections must still be valid nonempty stores.
    donor = {name:bytes(raw) + bytes(4) if len(raw) > 1 else data[name] for name,raw in parts.items()}
    return transfer(data, donor, sorted(entries))


def recorded(model, rows):
    """Every menu value in another config, keyed by slot. Copy-only settings carry their exact record."""
    values = {}
    for slot, (sid, c) in slots(model).items():
        if c["access"] == "COPY ONLY":
            try:
                values[slot] = donor_record(rows[sid])
            except ValueError:
                values[slot] = None
        else:
            values[slot] = c["current"]
    return values


def flags(rows):
    """Paired companion flags of a config, by store and decoded name."""
    return {(row["file"], name): (sid, row) for sid, row in rows.items()
            for name in [specifics.names(row)[1]] if name in specifics.PAIRED and row["kind"] == "bool"}


def partner(row):
    """The companion flag that travels with this setting, if any."""
    name = specifics.names(row)[1]
    return next((flag for flag, settings in specifics.PAIRED.items() if name in settings), None)


def preview(model, rows, values, *, private=False, found=None, theirs=None):
    """Return only compatible requested values. Never apply anything to a session.
    With found, the specifics context of another config, settings of another PC or player keep
    the local value. With theirs, the records of that config, a changed paired setting carries
    that config's companion flag."""
    available = slots(model)
    accepted, choices, skipped, companions = {}, {}, set(), {}
    mine, other = flags(rows), flags(theirs or {})
    held = {scope: set() for scope in specifics.SCOPES[1:]}
    for slot, raw in values.items():
        if slot not in available:
            skipped.add(LABELS.get(slot, "Unrecognized setting"))
            continue
        sid, c = available[slot]
        row = rows[sid]
        try:
            if c["access"] == "COPY ONLY":
                record = donor_value(row,raw)
                if record["raw_le"] != row["raw_le"]:
                    choices[sid] = raw
                accepted[sid] = stage.display(record)
                continue
            payload = encoded(row, raw)
        except (ValueError, TypeError, OverflowError, struct.error):
            if private:
                skipped.add(c["portable"]["label"])
                continue
            raise ValueError("Invalid value for " + c["portable"]["label"] + ".") from None
        same = payload.hex() == row["raw_le"]
        scope = found and not same and specifics.held(row, raw, found)
        if scope:
            held[scope].add(c["portable"]["label"])
            continue
        # Include unchanged selections so a preset can also undo a conflicting draft.
        accepted[sid] = c["current"] if same else raw
        pair = (row["file"], partner(row))
        if not same and pair in mine and pair in other:
            (flag, local), (_, incoming) = mine[pair], other[pair]
            if signature(local) == signature(incoming) and local["raw_le"] != incoming["raw_le"]:
                companions[sid] = {flag: stage.display(incoming)}
    check(accepted or any(held.values()), "No compatible settings found.")
    result = dict(values=accepted, skipped=sorted(skipped))
    if found:
        result["held"] = {scope: sorted(names) for scope, names in held.items()}
    if choices:
        result["choices"] = choices
    if companions:
        result["companions"] = companions
    return result


def apply_companions(data, rows, companions, edited):
    """Write the companion flags of edited paired settings. patch_store reverse verifies each store."""
    check(isinstance(companions, dict) and companions and companions.keys() <= rows.keys(),
          "Invalid companion flags.")
    paired = {(rows[sid]["file"], partner(rows[sid])) for sid in edited if sid in rows}
    updates, report = {}, []
    for sid, raw in sorted(companions.items()):
        row = rows[sid]
        name = specifics.names(row)[1]
        check(name in specifics.PAIRED and row["kind"] == "bool" and (row["file"], name) in paired
              and raw in ("true", "false"), "Unsupported companion flag.")
        new = stage.payload(row, raw == "true")
        check(new.hex() != row["raw_le"], "Companion flag has no change.")
        updates.setdefault(row["file"], {})[stage.identity(row)] = new
        report.append(dict(file=row["file"], key=row["key"], name=name, before=stage.display(row), stored=raw))
    out = dict(data)
    for name, changes in updates.items():
        out[name] = stage.patch_store(name, data[name], changes)
    return out, report


def kept(rows, incoming, donor, found=specifics.STRANGER, carried=()):
    """Differences an import leaves alone. Listed records by name, never the other config's values:
    specifics of another PC or player under kept, the rest under protected. Every other record outside
    the portable menu settings and the carried companion flags is only counted."""
    handled = {sid for sid, c in donor["controls"].items() if c.get("portable")}.union(carried)
    names, other = {scope: set() for scope in specifics.SCOPES}, 0
    for sid, row in incoming.items():
        mine = rows.get(sid)
        if sid in handled or mine and signature(mine) == signature(row) and mine["raw_le"] == row["raw_le"]:
            continue
        listed = specifics.entry(row)
        if listed:
            info = SLOTS.get(signature(row))
            names[listed["scope"]].add(info["label"] if info else listed["title"])
        else:
            other += 1
    same = dict(system=found["same_pc"], player=found["same_player"])
    protected = names["game"].union(*(names[s] for s in same if same[s]))
    return dict(protected=sorted(protected), kept={s: [] if same[s] else sorted(names[s]) for s in same},
                other=other)
