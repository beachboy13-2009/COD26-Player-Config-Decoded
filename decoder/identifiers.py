"""Offline name dictionary for profile IDs and CDB option tokens. Python 3.9+."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def profile_id(name):
    h = 0x811C9DC5
    for c in name.lower().encode("ascii"):
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08X}"


def option_id(name):
    # Effective starting state for these option labels only. Namespace unknown.
    h = 0x1C3DF88F34CD8249
    for c in name.encode("ascii"):
        h = ((h ^ c) * 0x100000001B3) & 0x7FFFFFFFFFFFFFFF
    return f"{h:016X}"


def schema(filename, section, scope, kind):
    title = filename.split("cod")[1][:2]
    store = ("P" if ".pm." in filename else "M") + ("L" if ".l." in filename else "")
    return f"{title}{store}/{section}/{scope}/{kind}"


def load(file, column, label, compute):
    result = {}
    with (HERE / file).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = row[column]
            if key in result or compute(row[label]) != key:
                raise ValueError("Invalid or duplicate identifier " + key)
            result[key] = row
    return result


NAMES = load("names.tsv", "id", "name", profile_id)
OPTIONS = load("options.tsv", "token", "option", option_id)


def lookup(filename, section, key, kind):
    ident, scope = key.split("@")
    entry = NAMES.get(ident)
    if entry and schema(filename, section, scope, kind) in entry["schemas"].split(","):
        return entry
    return None


def categories():
    with (HERE/"categories.tsv").open(encoding="utf-8") as f:
        return {r["token"]:r["category"] for r in csv.DictReader(f,delimiter="\t")}


CATEGORIES=categories()


def option_name(token):
    return OPTIONS[token]["option"] if token in OPTIONS else CATEGORIES.get(token)
