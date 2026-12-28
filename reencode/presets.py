"""Menu settings carried from another config into a draft, and the twelve-store ZIP of offline sessions."""
from collections import Counter
from io import BytesIO
import json
import re
import struct
import zipfile

import branches
import experimental
import stage
import specifics
from decode import check
from identifiers import lookup
from menu_paths import signature
from standard import PAGES
from player_text import typed
from transfer import transfer
from recover import paired_tokens

BLOCKED = {"candidate", "none", "shared"}
ZIP_LIMIT = len(stage.FILES) * stage.MAX + 65536


# Transfer these native assignments by their own declared signatures. Do not
# translate S244/S249 into quality levels or infer one value from another.
NATIVE_IMPORT = {
    ("s.1.0.cod26.txt", 0, "ReflectionProbeRelighting@0", "i32", 42543, 9045),
    ("s.1.0.cod26.txt", 0, "ReflectionProbeHalfResolution@0", "bool", 57752, 48403),
    ("s.1.0.cod26.txt", 0, "WaterWaveWetness@0", "bool", 57752, 20945),
    ("s.1.0.cod26.txt", 0, "WaterCausticsMode@0", "enum", 41499, 11445),
}


# Visible by field name in the current UI but absent from the older menu registry.
EXTRA_MENU = {
    (stage.MAIN, 1, "C84F0EB4@0", "string", 60628, 7764): ("Controller", "Motion Sensor Function (Weapon)"),
    (stage.MAIN, 1, "F1E25BF9@0", "bool", 57752, 48403): ("Interface", "DMZ Subtitles"),
}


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
    for sig, (category, label) in EXTRA_MENU.items():
        token = "menu-" + stage.fingerprint(stage.canonical(sig).encode())[:16]
        result.setdefault(sig, dict(slot=token, categories=[category], label=label))
    for sig in sorted(NATIVE_IMPORT):
        token = "native-" + stage.fingerprint(stage.canonical(sig).encode())[:16]
        result.setdefault(sig, dict(slot=token, categories=["Graphics"], label=sig[2].split("@")[0],
                                    native=True))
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
    if copy and stage.copy_rule(stage.identity(row)):
        return info
    if direct and (direct["kind"] in {"bool", "i32", "f32", "enum", "string", "word32"}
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
    check(signature(row) in SHARE_SLOTS and stage.copy_rule(ident) and ident[1] == 1
          and stage.donor_allowed(row),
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


def in_write_domain(domain, raw):
    if not isinstance(domain, str) or not domain:
        return False
    if domain.startswith("one of "):
        return str(raw) in domain[7:].split(", ")
    if domain == "boolean":
        return str(raw) in ("true", "false")
    if " to " in domain:
        try:
            lo, hi = map(float, domain.split(" to "))
            return lo <= float(raw) <= hi
        except (TypeError, ValueError):
            return False
    return False


def recorded(model, rows):
    """Every menu value in another config, keyed by slot. Copy-only settings carry their exact record."""
    values = {}
    for slot, (sid, c) in slots(model).items():
        row = rows[sid]
        restore = c["access"] == "EDIT" and stage.identity(row) in stage.RESTORE_RULES
        if c["access"] == "COPY ONLY" or (restore and not in_write_domain(c.get("domain"), c["current"])):
            try:
                values[slot] = donor_record(row)
            except ValueError:
                values[slot] = None if c["access"] == "COPY ONLY" else c["current"]
        else:
            values[slot] = c["current"]
    return values


FLAG_SIGNATURES = {(stage.PROFILES[0], 1, "E2482BDC@0", "bool", 57752, 48403)}
PARENT_SIGNATURES = {(stage.PROFILES[0], 1, key, "bool", 17649, 20945)
                     for key in ("21CD51FF@1", "68F63ADB@1")}


def flags(rows):
    """Paired companion flags of a config, by store and decoded name."""
    return {(row["file"], name): (sid, row) for sid, row in rows.items()
            for name in [specifics.names(row)[1]] if name in specifics.PAIRED and signature(row) in FLAG_SIGNATURES}


def partner(row):
    """The companion flag that travels with this setting, if any."""
    if signature(row) not in PARENT_SIGNATURES:
        return None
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
            restore = (c["access"] == "EDIT" and isinstance(raw, dict)
                       and stage.identity(row) in stage.RESTORE_RULES)
            if c["access"] == "COPY ONLY" or restore:
                record = donor_value(row,raw)
                if record["raw_le"] != row["raw_le"]:
                    scope = found and specifics.held(row, stage.display(record), found)
                    if scope:
                        held[scope].add(c["portable"]["label"])
                        continue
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
    check(private or accepted or any(held.values()), "No compatible settings found.")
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
        check(name in specifics.PAIRED and signature(row) in FLAG_SIGNATURES and (row["file"], name) in paired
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
            label = info["label"] if info else listed["title"]
            if mine is None and not info and row["file"] in stage.TEXTS:
                label = "Unrecognized local setting"
            names[listed["scope"]].add(label)
        else:
            other += 1
    same = dict(system=found["same_pc"], player=found["same_player"])
    protected = names["game"].union(*(names[s] for s in same if same[s]))
    return dict(protected=sorted(protected), kept={s: [] if same[s] else sorted(names[s]) for s in same},
                other=other)


# Sharing is independent of the menu-only archive import catalog. Keep old
# slot names, and pin every additional slot to all six signature components.
SHARE_FILE = "cod26-settings.json"
SHARE_VERSION = "cod26-settings-v2"
LEGACY_SHARE = "cod26-settings-v1"


def share_catalog():
    fields = {}
    for ident, rule in {**stage.RULES, **stage.DONOR_RULES}.items():
        sig = (*ident, int(rule["A"]), int(rule["B"]))
        fields[sig] = rule["label"]
    for sig in experimental.CATALOG:
        fields.setdefault(sig, lookup(*sig[:4])["name"])
    result = {}
    for sig, label in fields.items():
        slot = SLOTS[sig]["slot"] if sig in SLOTS else "field-" + stage.fingerprint(
            stage.canonical(sig).encode())[:16]
        result[sig] = (slot, label)
    check(len({slot for slot, _ in result.values()}) == len(result), "Duplicate share slot.")
    return result


SHARE_SLOTS = share_catalog()
SHARE_LABELS = dict(SHARE_SLOTS.values())
SHARE_TAGS = ("candidate", "unidentified", "risky", "inferred", "experimental", "copy", "readonly", "pending", "hidden")
SHARE_PRIVACY_GROUPS = ("risky", "unidentified")
SHARE_TAB_ORDER = ("Keyboard & Mouse", "Controller", "Graphics", "Audio", "Interface", "Account & Network")
ACCOUNT_SHARE_TAB = "Account & Network"
AUDIO_SHARE_TAB = "Audio"
INTERFACE_SHARE_TAB = "Interface"
SHARE_CATEGORY_COLORS = {
    "Keyboard & Mouse": "#7ab4ff", "Controller": "#bcf45b", "Graphics": "#efc27a",
    "Audio": "#c39bff", "Interface": "#84d9df", "Account & Network": "#8b9bb0"}
SHARE_SUBTAB_ORDER = {
    "Keyboard & Mouse": ("Mouse", "Keybinds", "Movement", "Combat"),
    "Controller": ("Controller", "Aiming", "Movement", "Combat"),
    "Graphics": ("Display", "Quality", "View"),
    "Audio": ("Audio", "Voice Chat"),
    "Interface": ("Global", "Readability", "Gameplay HUD"),
}
# ZIPs from the brief preset rollout; map into menu categories on read.
LEGACY_SHARE_PRESETS = {
    "mouse_aim": ("Keyboard & Mouse|Mouse",),
    "kbm_gameplay": ("Keyboard & Mouse|Movement", "Keyboard & Mouse|Combat"),
    "controller_aim": ("Controller|Aiming",),
    "motion": ("Controller|Aiming",),
    "controller_layout": ("Controller|Movement", "Controller|Combat"),
    "controller_gameplay": ("Controller|Movement", "Controller|Combat"),
    "kbm_keybind_preset": ("Keyboard & Mouse|Keybinds",),
}
LEGACY_SHARE_PRESET_IDS = tuple(LEGACY_SHARE_PRESETS)
INFERRED_RANGES = {"Inferred range", "Estimated range"}
OBSERVED_REGISTRY = {"O047", "O060", "O092", "R316", "O131", "O132", "O133",
                     "O187", "O188", "O189", "O190", "O191", "O192", "O196", "O197", "O235",
                     *("O" + str(n) for n in range(215, 233))}
CURRENT_MENU_NAMES = {
    "GyroBehaviorWeapon", "GyroBehaviorWeaponSensitivityHip", "GyroBehaviorWeaponSensitivityADS",
    "GyroTurretVehicleEnabled", "MouseGroundVehicleInvertPitch", "MouseFlyingVehicleInvertPitch",
    "ADSLowZoomSensitivity", "ADS2xZoomSensitivity", "ADS4xZoomSensitivity", "ADS6xZoomSensitivity",
    "ADS8xZoomSensitivity", "ADSHighZoomSensitivity", "ADSTimingSensitivity", "MouseMonitorDistanceCoeff",
    "MouseAcceleration", "MouseFilter", "MouseSmoothing", "DisplayMode", "Monitor", "GPUName", "RefreshRate",
    "Resolution", "AspectRatio", "SustainabilityReduceQualityIdle", "DLSSFrameGeneration",
    "FSRFrameInterpolation", "IntelXeFG", "ShadowFilteringQuality", "TerrainQuality", "DLSSModelUI",
    "DofWorldDisable", "DofWeaponDisable", "ImmerseSpatialAudio", "ImmersePersonalization",
    "VoiceOutputVolumeBoost", "VoiceInputVolumeBoost", "MuteLicensedMusic", "Language", "SubtitlesDMZ"}


def listed_by_default(page, controls):
    ids = page.get("ids") or []
    name = controls.get(ids[0], {}).get("name") if ids else None
    return bool(page.get("standard") or page.get("rid") in OBSERVED_REGISTRY
                or (page.get("evidence") == "suggested" and name in CURRENT_MENU_NAMES))


def setting_tags(model, sid):
    """Same tag vocabulary as the filter panel, unioned across every page that holds the record."""
    controls, c = model["controls"], model["controls"].get(sid)
    pages = [page for page in (*model.get("pages", ()), *model.get("extras", ())) if sid in page.get("ids", ())]
    tags = set()
    for page in pages or (None,):
        hidden = bool(page) and (page.get("role") == "offmenu"
                                 or (page.get("extra") and not listed_by_default(page, controls)))
        on = {
            "candidate": c and c.get("confidence") == "candidate",
            "unidentified": c and c.get("confidence") == "unidentified",
            "risky": bool(c and c.get("risky")),
            "inferred": bool(c and (c.get("trial") or {}).get("basis") in INFERRED_RANGES),
            "experimental": bool(c and c.get("trial")),
            "copy": bool(c and c.get("access") == "COPY ONLY"),
            "readonly": bool(c and c.get("access") == "READ ONLY"),
            "pending": bool(page and page.get("role") == "pending"),
            "hidden": hidden}
        tags.update(name for name, hit in on.items() if hit)
    return tags


def interface_share_subtab(page):
    section = page.get("section") or ""
    if section.startswith("HUD") or section in {"Crosshairs", "Motion Reduction"}:
        return "Gameplay HUD"
    if section.startswith("Subtitles") or "Readability" in section or "High Contrast" in section:
        return "Readability"
    return "Global"


def audio_share_subtab(page):
    section = page.get("section") or ""
    sub = page.get("subtab") or ""
    if sub == "Voice Chat" or section in {"Voice Chat", "Microphone"}:
        return "Voice Chat"
    return "Audio"


def october_share_subtab(tab, section):
    """Fold historical October-menu rows into the live settings nav."""
    text = section or ""
    if tab == "Keyboard & Mouse":
        if "Mouse" in text:
            return "Mouse"
        if "Keybind" in text:
            return "Keybinds"
        if "Combat" in text or "Overlay" in text:
            return "Combat"
        return "Movement"
    if tab == "Controller":
        if "Motion" in text or text == "Aiming":
            return "Aiming"
        if "Combat" in text or "Overlay" in text:
            return "Combat"
        if "Movement" in text or text == "Other":
            return "Movement"
        return "Controller"
    if tab == "Graphics":
        if any(word in text for word in ("View", "FOV", "Camera", "Accessib")):
            return "View"
        if "Quality" in text:
            return "Quality"
        return "Display"
    return None


def share_category_key(page):
    """Share exclusion bucket aligned with the settings side nav."""
    tab = page.get("tab")
    if tab in {"Quick Settings", "Experimental"} or tab not in SHARE_TAB_ORDER:
        return None
    if tab == ACCOUNT_SHARE_TAB:
        return ACCOUNT_SHARE_TAB
    sub = page.get("subtab") or ""
    if sub == "October menu":
        if tab == INTERFACE_SHARE_TAB:
            sub = interface_share_subtab(page)
        elif tab == AUDIO_SHARE_TAB:
            sub = audio_share_subtab(page)
        else:
            sub = october_share_subtab(tab, page.get("section") or "") or ""
    elif tab == INTERFACE_SHARE_TAB:
        sub = interface_share_subtab(page)
    elif tab == AUDIO_SHARE_TAB:
        sub = audio_share_subtab(page)
    if not sub:
        return tab
    return f"{tab}|{sub}"


def share_category_label(key):
    if "|" not in key:
        return key
    tab, sub = key.split("|", 1)
    if tab == AUDIO_SHARE_TAB and sub == "Audio":
        return AUDIO_SHARE_TAB
    return sub


def category_sort_key(key):
    tab, _, sub = key.partition("|")
    try:
        order = SHARE_TAB_ORDER.index(tab)
    except ValueError:
        order = len(SHARE_TAB_ORDER)
    subs = SHARE_SUBTAB_ORDER.get(tab, ())
    try:
        sub_order = subs.index(sub) if sub else -1
    except ValueError:
        sub_order = len(subs)
    return (order, sub_order, key)


def share_category_ids(model):
    keys = set()
    for page in (*model.get("pages", ()), *model.get("extras", ())):
        key = share_category_key(page)
        if key:
            keys.add(key)
    return sorted(keys, key=category_sort_key)


def category_id_allowed(tag):
    if tag in SHARE_PRIVACY_GROUPS or tag in LEGACY_SHARE_PRESET_IDS:
        return True
    if tag == ACCOUNT_SHARE_TAB:
        return True
    if "|" not in tag:
        return False
    tab, sub = tag.split("|", 1)
    return tab in SHARE_TAB_ORDER and bool(sub)


def normalize_share_exclusions(exclusions, model=None):
    extra = set()
    for tag in exclusions or ():
        if tag in SHARE_PRIVACY_GROUPS:
            continue
        if tag in LEGACY_SHARE_PRESET_IDS:
            extra.update(LEGACY_SHARE_PRESETS[tag])
        elif model is None and category_id_allowed(tag):
            extra.add(tag)
        elif model is not None and tag in share_category_ids(model):
            extra.add(tag)
    return sorted(extra)


def share_category_tags(model, sid):
    """Menu nav categories for optional share exclusions."""
    if sid not in model["controls"]:
        return set()
    pages = [page for page in (*model.get("pages", ()), *model.get("extras", ()))
             if sid in page.get("ids", ())]
    homes = [page for page in pages if page.get("tab") != "Quick Settings"]
    primary = [page for page in homes if page.get("subtab") != "October menu"]
    tags = set()
    for page in primary or homes or pages:
        key = share_category_key(page)
        if key:
            tags.add(key)
    return tags


share_preset_tags = share_category_tags


def clean_category_exclusions(value, model):
    check(isinstance(value, list) and all(isinstance(tag, str) for tag in value)
          and value == sorted(set(value)), "Invalid sharing request.")
    allowed = set(share_category_ids(model))
    mapped = []
    for tag in value:
        if tag in allowed:
            mapped.append(tag)
        elif tag in LEGACY_SHARE_PRESET_IDS:
            mapped.extend(LEGACY_SHARE_PRESETS[tag])
        else:
            check(False, "Invalid sharing request.")
    return sorted(set(mapped))


clean_preset_exclusions = clean_category_exclusions


def clean_exclusions(value):
    check(isinstance(value, list) and all(isinstance(tag, str) for tag in value)
          and value == sorted(set(value)) and all(category_id_allowed(tag) for tag in value),
          "Invalid settings document.")
    return value


def share_privacy_groups(model, omitted):
    omitted_ids = {item["id"] for item in omitted}
    groups = []
    for tag in SHARE_PRIVACY_GROUPS:
        members = [sid for sid in model["controls"] if tag in setting_tags(model, sid)]
        if members and all(sid in omitted_ids for sid in members):
            groups.append(tag)
    return groups


def shareable_slot(model, rows, sid):
    c, row = model["controls"][sid], rows[sid]
    if not shareable(c) or signature(row) not in SHARE_SLOTS or specifics.scope(row):
        return False
    try:
        route, payload, _ = share_value(c, row, c["current"])
        check(payload.hex() == row["raw_le"], "Value would change on export.")
    except (ValueError, OverflowError, struct.error):
        return False
    return True


def category_counts(model, rows):
    counts = {key: 0 for key in share_category_ids(model)}
    for sid in model["controls"]:
        if not shareable_slot(model, rows, sid):
            continue
        for key in share_category_tags(model, sid):
            counts[key] = counts.get(key, 0) + 1
    return counts


preset_counts = category_counts


def share_category_catalog(model, rows):
    counts = category_counts(model, rows)
    catalog = []
    for key in share_category_ids(model):
        count = counts.get(key, 0)
        if not count:
            continue
        tab = key.split("|", 1)[0]
        catalog.append(dict(id=key, group=tab, label=share_category_label(key),
                            color=SHARE_CATEGORY_COLORS.get(tab, "#8b9bb0"), count=count))
    return catalog


def shareable(control):
    """Eligibility only. The actual value must also pass the destination writer."""
    return bool(control.get("confidence") in {"native", "high", "verified", "candidate"}
                and not control.get("risky") and not control.get("local")
                and (control.get("access") in {"EDIT", "COPY ONLY"} or control.get("trial")))


def share_value(c, row, raw):
    """Validate a scalar with the same rules at both ends. No donor bytes on the wire."""
    check(shareable(c) and not specifics.scope(row) and signature(row) in SHARE_SLOTS,
          "Share contains a restricted setting.")
    check(isinstance(raw, str) and len(raw) <= 255, "Invalid shared value.")
    if row["file"] not in stage.TEXTS:
        tag, width = experimental.TAGS[row["kind"]]
        check(row.get("tag") == tag and (width is None or len(bytes.fromhex(row["raw_le"])) == width),
              "Incompatible stored type.")
    if c["access"] == "EDIT" and in_write_domain(c["domain"], raw):
        return "standard", encoded(row, raw), None
    spec = experimental.match(row)
    check(spec or signature(row) not in experimental.CATALOG, "Incompatible trial record.")
    # A proven archived token takes precedence over a tentative menu choice.
    restore = raw in stage.RESTORE_ONLY.get(stage.identity(row), ())
    if spec and not restore and (not spec.get("supplement") or raw in spec["choices"]):
        return "experimental", experimental.encode(row, raw, spec, allow_current=True), None
    # Reconstruct one exact-choice record locally from the destination signature.
    # A promoted writer may also accept a proven restore-only token.
    check(c["access"] == "COPY ONLY" or stage.identity(row) in stage.RESTORE_RULES,
          "No compatible choice.")
    value = typed(row["kind"], raw)
    payload = stage.payload(row, value)
    choice = donor_record(dict(row, value=value, raw_le=payload.hex()))
    return "copy", payload, choice


def collect_share(model, rows, exclusions=()):
    extra = set(clean_category_exclusions(sorted(set(exclusions)), model))
    values, counts, omitted = {}, Counter(), []
    for sid, c in model["controls"].items():
        row = rows[sid]
        if extra & share_category_tags(model, sid):
            reason = "Category exclusion"
        elif not shareable(c) or signature(row) not in SHARE_SLOTS or specifics.scope(row):
            if c.get("risky") or c.get("local"):
                reason = "Local or Risky"
            elif c.get("confidence") == "unidentified":
                reason = "Unidentified"
            else:
                reason = "No independent writer"
        else:
            slot, _ = SHARE_SLOTS[signature(row)]
            try:
                route, payload, _ = share_value(c, row, c["current"])
                check(payload.hex() == row["raw_le"], "Value would change on export.")
                check(slot not in values, "Duplicate setting.")
            except (ValueError, OverflowError, struct.error):
                reason = "Unsupported saved value"
            else:
                values[slot] = c["current"]
                counts[route] += 1
                continue
        omitted.append(dict(id=sid, reason=reason))
    privacy = share_privacy_groups(model, omitted)
    zip_exclusions = sorted(set(privacy) | extra)
    cat_counts = category_counts(model, rows)
    return values, dict(total=len(values), counts=dict(counts), omitted=omitted, privacy=privacy,
                        presets=list(extra), presetCounts=cat_counts, categoryCounts=cat_counts,
                        catalog=share_category_catalog(model, rows), exclusions=zip_exclusions)


def share_zip(model, rows, exclusions=()):
    values, summary = collect_share(model, rows, exclusions)
    check(values, "No supported settings to share.")
    # Default privacy exclusions are implicit on import. Preserve the two-key v2
    # document for recipients who still use the original v2 reader.
    sheet = dict(format=SHARE_VERSION, values=values)
    if summary["presets"]:
        sheet["exclusions"] = summary["exclusions"]
    body = stage.canonical(sheet).encode("utf-8")
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        z.writestr(zipfile.ZipInfo(SHARE_FILE), body, compress_type=zipfile.ZIP_DEFLATED)
    raw = stream.getvalue()
    check(read_share(raw) == values, "The settings ZIP did not verify.")
    return raw


def read_share_sheet(raw):
    """Return None only for an ordinary players ZIP. Never fall back for a malformed share."""
    with zipfile.ZipFile(BytesIO(raw)) as z:
        if SHARE_FILE not in z.namelist():
            return None
        f = z.getinfo(SHARE_FILE)
        check(len(z.infolist()) == 1 and 0 < f.file_size <= stage.MAX and not f.flag_bits & 1
              and f.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), "Invalid settings ZIP.")
        body = z.read(f)
    try:
        sheet = json.loads(body.decode("utf-8"), object_pairs_hook=stage.reject_duplicates)
        keys = set(sheet) if isinstance(sheet, dict) else set()
        check(isinstance(sheet, dict) and keys in ({"format", "values"}, {"exclusions", "format", "values"})
              and sheet["format"] in (SHARE_VERSION, LEGACY_SHARE)
              and isinstance(sheet["values"], dict), "Invalid settings document.")
        if "exclusions" in sheet:
            clean_exclusions(sheet["exclusions"])
        labels = SHARE_LABELS if sheet["format"] == SHARE_VERSION else LABELS
        check(0 < len(sheet["values"]) <= len(labels)
              and all(k in labels and isinstance(v, str) and len(v) <= 255
                      for k, v in sheet["values"].items())
              and stage.canonical(sheet).encode("utf-8") == body, "Invalid settings document.")
    except (RecursionError, UnicodeError, ValueError):
        raise ValueError("Invalid settings document.") from None
    return sheet


def read_share(raw):
    sheet = read_share_sheet(raw)
    return None if sheet is None else sheet["values"]


def preview_share(model, rows, values, exclusions=None):
    available = {SHARE_SLOTS[signature(row)][0]: sid for sid, row in rows.items()
                 if signature(row) in SHARE_SLOTS}
    stored = list(exclusions) if exclusions is not None else list(SHARE_PRIVACY_GROUPS)
    privacy = [tag for tag in stored if tag in SHARE_PRIVACY_GROUPS]
    presets = normalize_share_exclusions([tag for tag in stored if tag not in SHARE_PRIVACY_GROUPS], model)
    if not privacy:
        privacy = list(SHARE_PRIVACY_GROUPS)
    cat_counts = category_counts(model, rows)
    result = dict(values={}, skipped=[], held=dict(system=[], player=[]), protected=[], other=0,
                  match=dict(pc=False, player=False, vendor=specifics.gpu_vendor(rows)),
                  omissions=[], shared=len(values), experimental=[], choices={},
                  privacy=privacy, presets=presets, presetCounts=cat_counts, categoryCounts=cat_counts,
                  catalog=share_category_catalog(model, rows),
                  exclusions=sorted(set(privacy) | set(presets)))
    for slot, raw in sorted(values.items()):
        sid = available.get(slot)
        reason = "Setting not available in your current player profile"
        if sid is not None:
            row, c = rows[sid], model["controls"][sid]
            check(not c.get("local") and not c.get("risky") and not specifics.scope(row),
                  "Share contains a restricted setting.")
            try:
                route, payload, choice = share_value(c, row, raw)
            except (ValueError, OverflowError, struct.error) as error:
                reason = ("Incompatible record layout in your current profile"
                          if str(error) in ("Incompatible stored type.", "Incompatible trial record.")
                          else "Shared value is unsupported by your version")
            else:
                same = payload.hex() == row["raw_le"]
                result["values"][sid] = c["current"] if same else raw
                if route == "experimental":
                    result["experimental"].append(sid)
                if choice and not same:
                    result["choices"][sid] = choice
                continue
        label = SHARE_LABELS.get(slot, LABELS.get(slot, "Unknown setting"))
        result["omissions"].append(dict(field=label + " (" + slot + ")",
                                        reason=reason))
    return result


def omissions(rows, incoming, result, files, local):
    """Preview by complete signature, not position. Only show receiver-known names and keys."""
    def index(records):
        return {(signature(r), r.get("tag")): (sid, r) for sid, r in records.items()}

    mine, other = index(rows), index(incoming)
    carried = {flag for group in result.get("companions", {}).values() for flag in group}
    carried.update(paired_tokens(rows, result["values"]))
    details = []
    for key in sorted(mine.keys() | other.keys(), key=str):
        sig, tag = key
        file, section, field, kind, a, b = sig
        sid, row = mine.get(key, (None, None))
        incoming_row = other.get(key, (None, None))[1]
        if row is None:
            reason = "Source only or incompatible signature"
        elif incoming_row is None:
            reason = "Destination only or incompatible signature"
        elif row["raw_le"] == incoming_row["raw_le"] or sid in carried:
            continue
        elif sid in result["values"]:
            if sid in result.get("choices", {}):
                continue
            encoded_value = encoded(row, result["values"][sid]).hex()
            if encoded_value == incoming_row["raw_le"]:
                continue
            reason = "Destination formatting retained"
        elif specifics.scope(row):
            reason = "Protected " + specifics.scope(row) + " setting"
        elif key[0] in FLAG_SIGNATURES:
            reason = "No paired change"
        elif sig not in SLOTS:
            reason = "No approved menu link"
        elif sig[:4] not in stage.RULES and not stage.copy_rule(sig[:4]):
            reason = "No approved writer"
        else:
            reason = "Unsupported value or incompatible rule"
        # Donor-only native field names can be arbitrary text.
        label = SLOTS.get(sig, {}).get("label") or (specifics.names(row)[1] if row else None)
        if row is None and file in stage.TEXTS and sig not in SLOTS:
            field = "unrecognized text setting"
        title = (label + " · " if label else "") + f"{file} · {section} · {field} · {kind} · {a}/{b}"
        details.append(dict(field=title, reason=reason))
    for file in stage.EXTRA:
        if files[file] != local[file]:
            details.append(dict(field=file, reason="Whole file excluded from Import"))
    return details
