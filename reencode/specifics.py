"""Values the game writes itself, and settings that belong to one PC or player.

Scope game: never imported. Scope system: kept unless the import comes from this PC, except that a
GPU vendor feature also imports onto a PC with that vendor. Scope player: account flags, kept unless
the import comes from this player. Share replaces each value with a share placeholder by a neutral
value of its type."""
import csv
from pathlib import Path
import re

import stage
from decode import check

SCOPES = ("game", "system", "player")
VENDORS = {"nvidia": re.compile(r"nvidia|geforce|quadro|\b[gr]tx\b", re.I),
           "amd": re.compile(r"\bamd\b|radeon", re.I),
           "intel": re.compile(r"\bintel\b|\barc\b", re.I)}
SYSTEM, GPU = "s.1.0.cod26.txt", ("LastUsedGPU@0", "GPUName@0")
STRANGER = dict(same_pc=False, same_player=False, vendor=None)


def vendors(text):
    """'nvidia' for the whole setting, or 'DLSS=nvidia, XeSS=intel' for single choices."""
    if not text:
        return {}
    found = dict(part.split("=", 1) if "=" in part else ("*", part) for part in text.split(", "))
    check(set(found.values()) <= set(VENDORS) and ("*" not in found or len(found) == 1), "invalid vendor " + text)
    return found


# Flags the game sets because a setting changed. They travel with that setting and are never caught
# by FLAGS, even if a name looks like one.
COMPANIONS = {"HasPlayerChangedAimAssistSetting", "MobileQualityPresetOverridden", "appliedhudlayoutindex_wz",
              "appliedhudthemeindex_wz", "appliedhudlayoutindex_mp", "appliedhudthemeindex_mp"}
# Companions an import writes with their setting, by decoded name in the same profile store. Target and ADS
# Aim Assist are the only MW4 aim assist settings. The quality preset flag belongs to the mobile preset and
# the applied HUD indexes to HUD presets, and neither has an MW4 menu setting, so those stay unpaired.
PAIRED = {"HasPlayerChangedAimAssistSetting": {"TargetAssist", "AutoAim"}}
check(PAIRED.keys() <= COMPANIONS, "unlisted companion")
# Unlisted account flags and bookkeeping, by decoded name, so a new flag of a known kind stays local too.
FLAGS = (("player", re.compile(r"^(Has)?(Ever)?Seen|^HasEverPlayed|^Is[A-Z][a-z]+New$|Accepted|EULA|TwoFactor|2fa"
                               r"|OTP$|Verification|Enrolled|^FirstTime|PercentComplete|NotifRevision$|HintsSeen$"
                               r"|_unlocked$|FavoriteItems", re.I), "account flag"),
         ("game", re.compile(r"^Last(Used|Saved|Seen|Viewed|Visited|Opened|Menu|Record|Match|Session|Login|Launch"
                             r"|Detected)|LastPlayed|DLog|^loadingScreen_is_"), "written by the game"))


def load(path=Path(__file__).with_name("specifics.tsv")):
    found = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key, name = (row["file"], row["name"]), row["name"]
            hexid = bool(re.fullmatch(r"[0-9A-F]{8}", name))
            check(key not in found and row["scope"] in SCOPES and row["match"] in ("", "hardware", "device")
                  and re.fullmatch(r"blank|-?[0-9]+|", row["share"]) and row["reason"] and name and "@" not in name
                  and name.rstrip("*") not in COMPANIONS
                  and (row["file"] in stage.TEXTS and "*" not in name or row["file"] in stage.PROFILES
                       and (hexid or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\*?", name))), "invalid specific " + name)
            title = (row["reason"].split(",")[0] if hexid else row["reason"][0].upper() + row["reason"][1:]
                     if name.endswith("*") else name + " (" + row["reason"] + ")" if row["file"] in stage.PROFILES
                     else name)
            found[key] = dict(row, vendors=vendors(row["vendor"]), title=title)
    return found


LISTED = load()
PREFIXES = [(file, name[:-1], rule) for (file, name), rule in LISTED.items() if name.endswith("*")]
MARKED = dict(scope="game", vendors={}, match="", share="blank", reason="Marked DO NOT MODIFY by the game")


def names(row):
    """Store key without suffix, and the decoded name of a binary record."""
    label = row.get("label") if row["file"] in stage.PROFILES else None
    return row["key"].rsplit("@", 1)[0], label if label and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", label) else None


def entry(row):
    """The rule for a record: listed by key or decoded name, a listed name prefix, a DO NOT MODIFY line,
    or a known kind of flag. Companion flags of settings never match a flag pattern."""
    key, label = names(row)
    for name in (key, label):
        if name and (row["file"], name) in LISTED:
            return LISTED[(row["file"], name)]
    for file, prefix, rule in PREFIXES:
        if file == row["file"] and label and label.startswith(prefix):
            return rule
    if row["file"] in stage.TEXTS and "DO NOT MODIFY" in row.get("note", "").upper():
        return dict(MARKED, title=key)
    name = label or (key if row["file"] in stage.TEXTS else None)
    if name and name not in COMPANIONS:
        for scope, pattern, why in FLAGS:
            if pattern.search(name):
                return dict(scope=scope, vendors={}, match="", share="blank" if scope == "player" else "",
                            reason=why, title=name + " (" + why + ")")
    return None


def scope(row):
    listed = entry(row)
    return listed["scope"] if listed else None


def risky(row, rule=None, trial=None):
    """A setting an import from another PC or player keeps local, limited to a range or fixed list. Game
    values count only where the editor can write them. The list comes from the write rule, the game's own
    comment, a Boolean record or an experimental range."""
    listed = entry(row)
    if not listed or listed["scope"] == "game" and not (rule or trial):
        return False
    declared = (rule or {}).get("domain") or (row.get("hint") or "" if row["file"] in stage.TEXTS else "")
    return bool(trial or row.get("text_type", row["kind"]) == "bool" or declared == "boolean"
                or declared.startswith("one of ") or " to " in declared)


def gpu_vendor(rows):
    for key in GPU:
        for row in rows.values():
            if row["file"] == SYSTEM and row["key"] == key:
                found = [v for v, pattern in VENDORS.items() if pattern.search(str(row["value"]))]
                if len(found) == 1:
                    return found[0]
    return None


def context(mine, theirs, account=None, other_account=None):
    """How an import relates to this config. Compares values without returning any of theirs."""
    def fields(rows, kind):
        return {sid: str(r["value"]) for sid, r in rows.items() if (entry(r) or {}).get("match") == kind}
    hardware, devices = fields(mine, "hardware"), fields(mine, "device")
    other = {**fields(theirs, "hardware"), **fields(theirs, "device")}
    same_pc = (bool(hardware) and all(v and other.get(sid) == v for sid, v in hardware.items())
               and any(v and other.get(sid) == v for sid, v in devices.items()))
    return dict(same_pc=same_pc, same_player=bool(account) and account == other_account, vendor=gpu_vendor(mine))


def held(row, value, found=STRANGER):
    """None when an import may set this value here, otherwise the scope that keeps the local value."""
    listed = entry(row)
    if not listed:
        return None
    if listed["scope"] == "player":
        return None if found["same_player"] else "player"
    if listed["scope"] == "system" and not found["same_pc"] and listed["vendors"]:
        need = listed["vendors"].get("*", listed["vendors"].get(value))
        return None if need is None or need == found["vendor"] else "system"
    return None if listed["scope"] == "system" and found["same_pc"] else listed["scope"]


def placeholder(row, share="blank"):
    """Empty or zero of the record's type, or the listed whole number such as -1 for 'none'."""
    old = bytes.fromhex(row["raw_le"])
    if row["file"] in stage.PROFILES:
        if share != "blank" and row["kind"] == "i32":
            return stage.payload(row, int(share))
        return b"\0" if row["kind"] == "string" else bytes(len(old))
    kind = row["text_type"]
    if kind == "f32":
        places = len(row["value"].partition(".")[2])
        return ("0." + "0" * places if places else "0").encode()
    if kind in ("i32", "word32"):
        return (share if share != "blank" and kind == "i32" else "0").encode()
    return b""


def strip(data):
    """New stores with every value marked for sharing replaced. The input is never changed."""
    out = dict(data)
    for name in stage.PROFILES + stage.TEXTS:
        edits = {}
        for row in stage.parse_store(name, data[name])[0]:
            listed = entry(row)
            if listed and listed["share"]:
                new = placeholder(row, listed["share"])
                if new != bytes.fromhex(row["raw_le"]):
                    edits[stage.identity(row)] = new
        if edits:
            out[name] = stage.patch_store(name, data[name], edits)
    return out
