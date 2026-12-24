"""Rebuild the compact UI index from a local checkout of ate47/bo7-source."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from identifiers import NAMES, OPTIONS, profile_id

# Search order matters. A newer definition takes priority over the older UI.
FILES = {
  "oct": [
    "src-2026-10-17",
    "code_post_gfx.json",
    "b104d4c89031b74e4ae982bee776ae15d2ade3cd"
  ],
  "nov": [
    "src-2025-11-10",
    "code_post_gfx.json",
    "3d3c87dfd10ce9301df793b2668528fee5b64ac1"
  ],
  "beta": [
    "beta",
    "global.json",
    "8a86656da23026475c1770c802b3e7c6d415aa4b"
  ],
  "betaGfx": [
    "beta",
    "code_post_gfx.json",
    "1d0d30bc6fa08515625eb7fe1567ee41c3cc5617"
  ]
}
SUBDIR = Path("scriptbundle/hash_58d62b561648bc74/hashed")
FIELDS = ["source","token","profile","id","widget","ui_key","labels","step","fd2c","4912","ac7d","14ed"]


def build(root, out):
    seen_tokens, seen_profiles = set(), set()
    with out.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(FIELDS)
        for source, (folder, name, sha) in FILES.items():
            raw = (root / folder / SUBDIR / name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != sha:
                raise ValueError("unexpected source revision for " + source)
            added = set()
            for key, data in json.loads(raw).items():
                token = key.removeprefix("#hash_").upper().zfill(16)
                label = data.get("#profileoption", "")
                ident = profile_id(label) if label else ""
                if token in seen_tokens:
                    continue
                if token not in OPTIONS and (not ident or ident in seen_profiles):
                    continue
                if ident in NAMES and NAMES[ident]["name"].lower() != label.lower():
                    raise ValueError("conflicting profile spelling " + ident)
                labels = "|".join((x or {}).get("#reference", "") for x in data.get("#labels", []))
                w.writerow(["registry_"+source, token, label, ident, data["#type"], data["#name"], labels,
                            data.get("#defaultstep"), data.get("#hash_fd2c10859cd7d0a1"),
                            data.get("#hash_49121a30b14c768f"), data.get("#hash_ac7d2da0d1e25b74"),
                            data.get("#hash_14edc16f5835bee")])
                seen_tokens.add(token)
                added.add(ident)
            seen_profiles.update(added)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.root, args.out)
