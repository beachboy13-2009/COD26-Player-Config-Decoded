"""Rebuild the public views from the frozen archive and value-free dictionaries."""
import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

import read_profile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PLAYER = ROOT / "archive" / "player.26"
sys.path.insert(0, str(ROOT / "reencode"))
import stage
import experimental
import standard
from identifiers import lookup, profile_id
from menu_paths import signature


def require(ok, message):
    if not ok:
        raise ValueError(message)


def csv_rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def as_csv(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def profiles(outputs):
    rows = []
    sources, views = {}, {}
    for store in stage.PROFILES:
        sources[store] = (PLAYER / "ACCOUNT" / store).read_text(encoding="utf-8").splitlines()
        views[store] = ["// COD26 profile layout. Values are omitted. Angle brackets indicate payload types.",
                        "// Matching the ID supports a spelling. Gameplay effects require separate evidence.", ""]
    for item in csv_rows("profile-layout.csv"):
        store, line, ident = item["store"], int(item["line"]), item["id_hex"]
        scope, a, b = (int(item[k]) for k in ("suffix", "descriptor_a", "descriptor_b"))
        kind = item["kind"]
        source = sources[store]
        label, rest = source[line - 1].split("@", 1)
        require(label == ident or profile_id(label) == ident, "Archive key differs at " + ident)
        require(rest.startswith(f"{scope};{a};{b} ="), "Archive descriptors differ at " + ident)
        match = lookup(store, 1, f"{ident}@{scope}", kind)
        name = match["name"] if match else ""
        status = "hash_matched" if match else "unresolved"
        rows.append(dict(store=store, line=line, id_hex=ident, suffix=scope,
                         descriptor_a=a, descriptor_b=b, name=name, name_status=status,
                         earlier_binary_key_and_descriptors_match=True, earlier_binary_type=kind))
        views[store] += [f"// {ident} [{status.replace('_', ' ')}] {kind}", f"{name or ident}@{scope};{a};{b} = <{kind}>", ""]
    for store, lines in views.items():
        outputs["decoded/" + store + ".txt"] = "\n".join(lines)
    outputs["data/field-map.csv"] = as_csv(rows)
    outputs["data/field-map.json"] = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    return rows


def legacy(outputs, named):
    counts = Counter()
    names = {}
    total = 0
    for path in sorted((PLAYER / "ACCOUNT").glob("g.cod25*.b[01]")):
        for row in read_profile.profile(path.read_bytes(), {}):
            total += 1
            ident = row["id_hex"]
            entry = lookup(path.name, row["section"], f"{ident}@{row['suffix']}", row["kind"])
            if entry:
                counts[ident] += 1
                names[ident] = entry["name"]
    extra = [dict(id_hex=k, name=names[k], record_count=counts[k])
             for k in sorted(names.keys() - named, key=lambda i: names[i].lower())]
    outputs["data/cod25-additional-names.csv"] = as_csv(extra)
    associations = csv_rows("menu-profile-evidence.csv")
    for row in associations:
        ident = row["profile_id"]
        row["profile_scope"] = ("COD26" if ident in named else "COD25 only" if ident in names
                                else "not mapped in supplied profiles")
    outputs["data/menu-profile-evidence.csv"] = as_csv(associations)
    return sum(counts.values()), total, len(extra)


def coverage(outputs, rows):
    # The archived .b files are rendered text. Read signatures from the layout, never as live files.
    records = {}
    for r in rows:
        sig = (r["store"], 1, f"{r['id_hex']}@{r['suffix']}", r["earlier_binary_type"],
               r["descriptor_a"], r["descriptor_b"])
        records[sig] = r["name"]
    for file in stage.TEXTS:
        parent = PLAYER / "ACCOUNT" if file.startswith("g.") else PLAYER
        for r in stage.parse_store(file, (parent / file).read_bytes())[0]:
            records[signature(r)] = r["key"].rsplit("@", 1)[0]
    links = defaultdict(list)
    for rid, (_, signatures) in standard.PAGES.items():
        for sig in signatures:
            if sig in records:
                links[sig].append(rid)
    result = []
    counts, trials = Counter(), Counter()
    for sig, name in records.items():
        file, section, key, kind, a, b = sig
        ident = sig[:4]
        rule = stage.RULES.get(ident) or stage.DONOR_RULES.get(ident)
        mode = "read only"
        if rule and (int(rule["A"]), int(rule["B"])) == (a, b):
            mode = "direct" if ident in stage.RULES else "copy only"
        else:
            rule = {}
        counts[mode] += 1
        guide = experimental.CATALOG.get(sig)
        if guide:
            trials[mode] += 1
        token = rule.get("tokens", "").split(",")[0]
        result.append(dict(name=name, mode=mode, store=file, section=section, key=key, type=kind,
                           basis=rule.get("basis", ""), name_source="native" if not section else "map" if name else "",
                           example_bundle="#hash_" + format(int(token, 16), "x") if token else "",
                           descriptor_a=a, descriptor_b=b, experimental=guide["basis"] if guide else "",
                           menu_rows=" ".join(links.get(sig, []))))
    require(len(records) == 1191 and len(rows) == 953, "Unexpected snapshot layout")
    require((counts["direct"], counts["copy only"], sum(trials.values())) ==
            (len(stage.RULES), len(stage.DONOR_RULES), len(experimental.CATALOG)), "Rule off the reference layout")
    outputs["data/editor-coverage.csv"] = as_csv(sorted(result, key=lambda r: (
        (r["name"] or r["key"]).lower(), r["store"], r["key"])))
    return counts, trials, len(links), len({rid for items in links.values() for rid in items})


def generate():
    outputs = {}
    rows = profiles(outputs)
    known = [r for r in rows if r["name"]]
    missing = [r for r in rows if not r["name"]]
    named = {r["id_hex"] for r in known}
    unknown = {r["id_hex"] for r in missing}
    legacy_known, legacy_total, extra = legacy(outputs, named)
    counts, trials, linked, pages = coverage(outputs, rows)
    lines = ["# Reference coverage", "",
             "Generated by [rebuild.py](../tools/rebuild.py) from the archived profile layout and the rules in this checkout.",
             "", "## Profile names", "",
             "| Store | Matched records | Total | Unresolved |", "|---|---:|---:|---:|"]
    for store in stage.PROFILES:
        total = sum(r["store"] == store for r in rows)
        matched = sum(r["store"] == store for r in known)
        lines.append(f"| [`{store}`](../decoded/{store}.txt) | {matched} | {total} | {total - matched} |")
    lines += [f"| **COD26** | **{len(known)}** | **{len(rows)}** | **{len(missing)}** |", "",
              f"**{len(known)/len(rows):.2%}** of profile records have a matching name. Repeated IDs count once per "
              f"record. There are {len(named)} named and {len(unknown)} [unresolved IDs](UNRESOLVED.md).", "",
              f"The eight archived COD25 streams have {legacy_known:,} matches in {legacy_total:,} records. "
              f"[{extra} names](cod25-additional-names.csv) occur only in the COD25 set.", "",
              "## Editor access", "", "The [full table](editor-coverage.csv) includes the 238 native text assignments. "
              "The last column below is a subset of each row.", "",
              "| Standard access | Records | Also experimental |", "|---|---:|---:|"]
    for mode in ("direct", "copy only", "read only"):
        lines.append(f"| {mode.title()} | {counts[mode]} | {trials[mode]} |")
    lines += [f"| **Total** | **{sum(counts.values()):,}** | **{sum(trials.values())}** |", "",
              f"The [menu](../decoder/menu_pages.tsv) has {len(standard.PAGES)} rows. After the "
              f"[editor overrides](../reencode/standard.py), {pages} rows link to {linked} distinct assignments. "
              "Some rows group multiple settings. Headers, actions and pending mappings can have no linked assignment. "
              "Hidden settings and search offer additional ways to browse.", ""]
    outputs["data/README.md"] = "\n".join(lines)
    for title, subset, filename in [("Matched profile names", known, "FIELD-NAMES"),
                                    ("Unresolved profile records", missing, "UNRESOLVED")]:
        lines = ["# " + title, "", f"{len(subset)} records across {len({r['id_hex'] for r in subset})} IDs. "
                 "[Coverage](README.md) · [Evidence](../decoder/names.tsv) · [Contributing](../CONTRIBUTING.md)", "",
                 "| Name | ID | Scope | Kind | A | B | Archive line |", "|---|---|---|---|---:|---:|---|"]
        for r in sorted(subset, key=lambda x: ((x["name"] or x["id_hex"]).lower(), x["store"], x["suffix"])):
            location = f"{r['store']}#L{r['line']}"
            lines.append(f"| {r['name'] or '—'} | `{r['id_hex']}` | @{r['suffix']} | "
                         f"{r['earlier_binary_type']} | {r['descriptor_a']} | {r['descriptor_b']} | "
                         f"[{r['store']} L{r['line']}](../archive/player.26/ACCOUNT/{location}) |")
        outputs["data/" + filename + ".md"] = "\n".join(lines) + "\n"
    return outputs


def rebuild(write=False):
    for name, content in generate().items():
        path = ROOT / name
        if write:
            path.write_bytes(content.encode("utf-8"))
        else:
            require(path.read_bytes() == content.encode("utf-8"), f"Outdated {name}. Run tools/rebuild.py --write")
    print("Reference outputs " + ("refreshed" if write else "verified"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace generated reference files")
    rebuild(parser.parse_args().write)
