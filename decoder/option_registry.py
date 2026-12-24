"""Historical UI metadata keyed by explicit bundle token and by declared profile name."""
import csv
from collections import defaultdict
from identifiers import HERE, NAMES, profile_id


with (HERE / "registry_en.tsv").open(encoding="utf-8", newline="") as stream:
    ENGLISH = {r["reference"]: r["english"] for r in csv.DictReader(stream, delimiter="\t")}


def load_index():
    tokens, profiles = {}, defaultdict(list)
    with (HERE / "option_registry.tsv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            token, ident, name = r["token"], r["id"], r["profile"]
            if len(token) != 16 or token in tokens or f"{int(token,16):016X}" != token:
                raise ValueError("bad bundle token " + token)
            if (profile_id(name) if name else "") != ident:
                raise ValueError("bad bundle profile " + name)
            if ident in NAMES and NAMES[ident]["name"].lower() != name.lower():
                raise ValueError("profile spelling conflict " + ident)
            item = dict(source=r["source"], token=token, widget=r["widget"], ui_key=r["ui_key"])
            if r["labels"]:
                item["label_refs"] = r["labels"].split("|")
            if item["source"] == "registry_oct":
                if item["ui_key"] in ENGLISH:
                    item["caption"] = ENGLISH[item["ui_key"]]
                if "label_refs" in item:
                    # Preserve unresolved slots and order. Captions are never stored-value maps.
                    item["choice_captions"] = [ENGLISH.get(ref) for ref in item["label_refs"]]
            if r["step"]:
                item["default_step"] = r["step"]
            params = {k:r[k] for k in ("fd2c", "4912", "ac7d", "14ed") if r[k]}
            if params:
                item["numeric_keys"] = params
            if ident:
                item.update(profile_option=name, id=ident)
                profiles[ident].append(item)
            tokens[token] = item
    return tokens, dict(profiles)


BY_TOKEN, BY_ID = load_index()


def attach(row):
    # Caller has already checked the file, section, scope and type against names.tsv.
    if not row["identifier_match"]:
        return
    options = BY_ID.get(row["field_id"])
    if options:
        row["profile_options"] = options
        if row["evidence"] == "lexical":
            row["name_status"] = "high"
            row["evidence"] = "lexical+" + options[0]["source"]


def describe(item):
    source = {"registry_oct":"Oct 2026", "registry_nov":"Nov 2025",
              "registry_beta":"Beta", "registry_betaGfx":"Beta"}[item["source"]]
    def readable(s):
        key = s.lstrip("&#")
        return "" if key.startswith("hash_") else key.rsplit("/", 1)[-1]
    parts = [source + " UI", item["widget"], item.get("caption") or readable(item["ui_key"])]
    refs = item.get("label_refs", [])
    if refs and item["widget"] in ("Dropdown","ToggleButton"):
        labels = item.get("choice_captions") or [readable(s) for s in refs]
        if any(labels):
            parts.append("labels " + ", ".join(s or "?" for s in labels))
    if item["widget"] == "SliderBarWithEditBox":
        numbers = item.get("numeric_keys", {})
        if "fd2c" in numbers and "4912" in numbers:
            parts.append("UI bounds? " + numbers["fd2c"] + " to " + numbers["4912"])
        elif "4912" in numbers:
            parts.append("UI maximum? " + numbers["4912"])
        if "default_step" in item:
            parts.append("UI step " + item["default_step"])
    return "   /   ".join(x for x in parts if x)
