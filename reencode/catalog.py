"""Check the reviewed extension against the pinned COD26 UI and profile dictionaries."""
import csv
from pathlib import Path
import re
from decode import check
from identifiers import lookup
from option_registry import BY_ID
from read_player import PROFILES, TEXTS

HERE = Path(__file__).resolve().parent
TOKEN = re.compile(r"[a-z][a-z0-9_]{0,62}")


def choices(domain):
    check(domain.startswith("one of "), "expected a fixed list")
    return domain[7:].split(", ")


def observed(kind, rule, options):
    """Stored values proven by game-written profiles or a cited in-game mapping. See STANDARD.md."""
    domain = rule["domain"]
    if kind == "string":
        tokens = choices(domain)
        check(len(tokens) == len(set(tokens)) >= 2 and all(TOKEN.fullmatch(t) for t in tokens)
              and "hold_melee" not in tokens, "invalid observed token list")
        check(all(len(tokens) <= len(o.get("label_refs") or tokens) for o in options), "more tokens than choices")
    elif kind == "bool":
        check(domain == "boolean", "expected profile Boolean")
    else:
        check(kind == "i32" and domain == "0 to 1", "invalid observed domain")
        check(options and all(o["widget"] in ("Dropdown", "ToggleButton") and len(o.get("label_refs") or []) == 2
                              for o in options), "ambiguous two-state control")


def validate_binary(key, rule):
    name, section, field, kind = key
    check(name in PROFILES and section == 1, "wrong profile section")
    item = lookup(name, section, field, kind)
    check(item and rule["label"] == item["name"], "unmapped profile signature " + field)
    options = [o for o in BY_ID.get(field[:8], []) if o["source"] == "registry_oct"]
    listed = rule["tokens"].split(",") if rule["tokens"] else []
    check((options or rule["basis"] == "observed") and sorted(o["token"] for o in options) == listed,
          "registry tokens changed for " + field)
    check(all(o["profile_option"].lower() == item["name"].lower() for o in options),
          "registry spelling mismatch")
    if rule["basis"] == "registry_bool":
        check(kind == "bool" and rule["domain"] == "boolean", "expected profile Boolean")
        labels = {tuple(o.get("label_refs", [])) for o in options}
        check(len(labels) == 1 and all(len(refs) == len(set(refs)) == 2 and all(refs) for refs in labels)
              and all(o["widget"] in ("Dropdown", "ToggleButton") for o in options),
              "ambiguous switch " + field)
    elif rule["basis"] == "observed":
        observed(kind, rule, options)
    elif rule["basis"] == "peer":
        lo, hi = map(float, rule["domain"].split(" to "))
        check(kind == "f32" and lo < hi and all(o["widget"] == "SliderBarWithEditBox" for o in options),
              "invalid peer slider " + field)
    else:
        check(rule["basis"] == "donor" and rule["domain"] == "same signature only", "invalid basis")
        allowed = {"string": {"Dropdown"}, "f32": {"SliderBarWithEditBox"},
                   "i32": {"Dropdown", "SliderBarWithEditBox"}}
        check(len({(o["widget"], o["ui_key"]) for o in options}) == 1 and
              all(o["widget"] in allowed.get(kind, set()) for o in options), "ambiguous donor rule")
        if kind == "string":
            check(all(len(o.get("label_refs", [])) >= 2 for o in options), "missing choices")


def validate_text(key, rule):
    """Uncommented text tokens. The list may include the blank default."""
    check(key[0] in TEXTS and key[1] == 0 and key[3] == "text" and not rule["tokens"] and
          key[2].rsplit("@", 1)[0] == rule["label"], "invalid text signature")
    tokens = choices(rule["domain"])
    check(rule["basis"] == "observed" and len(tokens) == len(set(tokens)) >= 2 and
          all(t == "" or TOKEN.fullmatch(t) for t in tokens), "invalid text choices")


def load_extra(original, path=HERE / "expanded.tsv"):
    edit, donor = {}, {}
    with path.open(encoding="utf-8", newline="") as stream:
        for rule in csv.DictReader(stream, delimiter="\t"):
            key = (rule["file"], int(rule["section"]), rule["key"], rule["kind"])
            check(key not in original and key not in edit and key not in donor, "duplicate signature")
            check(all(0 <= int(rule[s]) <= 65535 for s in ("A", "B")), "invalid descriptors")
            check("cloud" not in key[2].lower() and "hold_melee" not in rule["domain"], "protected control")
            if rule["basis"] == "native":
                check(key[0] in TEXTS and key[1] == 0 and not rule["tokens"] and
                      key[2].rsplit("@", 1)[0] == rule["label"] and
                      key[3] in ("bool", "enum", "i32", "f32"), "invalid native signature")
            elif key[0] in TEXTS:
                validate_text(key, rule)
            else:
                validate_binary(key, rule)
            target = donor if rule["basis"] == "donor" else edit
            target[key] = rule
    return edit, donor
