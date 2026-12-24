"""Print one archived public text profile with the current matched names."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = json.loads((ROOT / "data/field-map.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", choices=sorted({row["store"] for row in rows}),
                        default="g.cod26.1.0.b", nargs="?")
    store = parser.parse_args().store
    lines = (ROOT / "archive/player.26/ACCOUNT" / store).read_text(encoding="utf-8").splitlines()
    for row in rows:
        if row["store"] == store:
            rest = lines[row["line"] - 1].split("@", 1)[1]
            print((row["name"] or row["id_hex"]) + "@" + rest)


if __name__ == "__main__":
    main()
