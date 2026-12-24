"""Value-free navigation. No lookup here grants edit access or changes an identifier."""
from collections import defaultdict
import csv
from pathlib import Path


def signature(row):
    return (row["file"], row.get("section", 0), row["key"], row.get("text_type", row["kind"]),
            row["A"], row["B"])


def load(path):
    pages, index = {}, defaultdict(list)
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            rid = row["rid"]
            if rid in pages or row["evidence"] not in {
                    "registry", "menu-id", "name", "profile", "inferred", "shared", "candidate", "none"}:
                raise ValueError("bad menu placement " + rid)
            links = []
            for raw in filter(None, row.pop("links").split("|")):
                file, section, key, kind, a, b = raw.split(":")
                sig = (file, int(section), key, kind, int(a), int(b))
                if sig in links:
                    raise ValueError("duplicate link " + rid)
                links.append(sig)
            if bool(links) == (row["evidence"] == "none"):
                raise ValueError("missing or unexpected links " + rid)
            row["variants"] = len(links)
            pages[rid] = (row, links)
            for sig in links:
                index[sig].append(row)
    return pages, dict(index)


PAGES, INDEX = load(Path(__file__).with_name("menu_pages.tsv"))


def annotate(row):
    paths = INDEX.get(signature(row), [])
    if paths:
        row["menu_locations"] = paths


def comments(row):
    for place in row.get("menu_locations", []):
        path = " / ".join(place[k] for k in ("tab", "subtab", "section", "parent", "label") if place[k])
        extra = f', {place["variants"]} variants' if place["variants"] > 1 else ""
        yield f'//   Menu [{place["evidence"]}{extra}]   {path}'
