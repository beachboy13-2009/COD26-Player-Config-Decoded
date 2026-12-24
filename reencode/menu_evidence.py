"""Review one volunteered in-game change across four private twelve-store captures."""
import argparse
import json
from pathlib import Path

import stage
from decode import check
from menu_paths import PAGES, signature
from player_text import source
from menu_editor import records

PROTECTED = {"S076", "S178"}


def isolate(rid, baseline, unchanged, alternate, restored):
    check(rid in PAGES and rid not in PROTECTED, "unknown or protected menu row")
    page, links = PAGES[rid]
    check(links, "no target signature for this row")
    check(set(baseline) == set(unchanged) == set(alternate) == set(restored) == set(stage.FILES),
          "each capture needs all twelve stores")
    check(unchanged == baseline, "control save differs from baseline")
    check(restored == baseline, "returned save differs from baseline")
    check(all(alternate[f] == baseline[f] for f in stage.EXTRA), "container changed")
    a, b = records(baseline), records(alternate)
    check(a.keys() == b.keys(), "record inventory changed")
    changed = []
    for sid, old in a.items():
        check(signature(old) == signature(b[sid]), "descriptor drift")
        if old["raw_le"] != b[sid]["raw_le"]:
            changed.append(sid)
    check(len(changed) == 1, "expected one isolated record, found " + str(len(changed)))
    sid, = changed
    row = a[sid]
    sig = signature(row)
    check(sig in links, "changed record does not match the selected widget")
    check(set(links) <= {signature(r) for r in a.values()}, "missing sibling signature")
    # Account even for whitespace, unrelated text metadata and resized string length bytes.
    name = row["file"]
    expected = dict(baseline)
    expected[name] = stage.patch_store(name, baseline[name], {sig[:4]: bytes.fromhex(b[sid]["raw_le"])})
    check(expected == alternate, "unrelated bytes changed outside the isolated payload")
    return dict(rid=rid, label=page["label"], file=name, section=sig[1], key=sig[2],
                kind=sig[3], A=sig[4], B=sig[5], unchanged_records=len(a) - 1,
                unchanged_linked_variants=len(links) - 1, stores=len(baseline),
                finding="isolated change and return", access_changed=False)


def check_captures(rid, paths):
    check(len(paths) == 4 and len({(p.stat().st_dev, p.stat().st_ino) for p in paths}) == 4,
          "supply four distinct capture files")
    # source() accepts only the original 12 basenames, rejecting any generated ZIP with audit.json.
    return isolate(rid, *(source(path) for path in paths))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rid", help="row code from the inspector or menu_pages.tsv")
    parser.add_argument("captures", nargs=4, type=Path, help="baseline, unchanged, alternate, restored ZIPs")
    args = parser.parse_args()
    print(json.dumps(check_captures(args.rid, args.captures), indent=2))
