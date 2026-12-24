"""Find fields following known UI changes across independent copies. No game writes."""
import argparse
import json
from pathlib import Path
import re
import struct
import zipfile
from read_player import collect, snapshot, metadata, val, check, EXTRA


def sample(path):
    sets=collect(path)
    check(len(sets)==1,"each capture must contain one copied snapshot only")
    return snapshot(next(iter(sets.values())),"Input")


def series(records):
    # Independent baseline and unchanged control, N rounds, independent reset.
    start, control, *rounds, end=records
    first=start["raw_le"]
    if control["raw_le"]!=first or end["raw_le"]!=first:
        return "drift"
    if len({r["raw_le"] for r in records})>2:
        return "more_than_two_states"
    return "".join("1" if r["raw_le"]!=first else "0" for r in rounds)


def match(plan, captures):
    check(isinstance(plan,dict) and plan,"provide a JSON object of label to bit pattern")
    check(all(isinstance(v,str) and re.fullmatch("[01]+",v) and "1" in v for v in plan.values()),
          "patterns must have at least one 1 and contain only bits")
    check(len(set(plan.values()))==len(plan),"each control needs a different pattern")
    by_code={v:k for k,v in plan.items()}
    check(all(len(v)==len(captures)-3 for v in plan.values()),
          "need baseline, unchanged control, one capture per bit and a restored capture")
    files=set(captures[0])
    check(files and all(set(x)==files for x in captures),"file set changed between captures")
    results={label:[] for label in plan}
    other=[]
    for name in sorted(files):
        stores=[c[name][0] for c in captures]
        keys=stores[0].keys()
        check(all(t.keys()==keys for t in stores),name+" field set changed. Compare full dumps.")
        for key in keys:
            rows=[t[key] for t in stores]
            check(len({metadata(r) for r in rows})==1,name+" "+key+" type or descriptors changed")
            if len({r["raw_le"] for r in rows})==1:
                continue
            # Header checksum changes are consequences, never menu controls.
            if name in EXTRA and key in {"crc","bytes.16","length","version","bytes.0"}:
                continue
            code=series(rows)
            entry=dict(file=name,key=key,kind=rows[0]["kind"],pattern=code)
            if code in by_code:
                entry["values"]=[val(r) for r in rows]
                entry["positions"]=[r.get("offset",r.get("line")) for r in rows]
                if name in EXTRA:
                    entry["caution"]="Container location only. Reordering can move other slots."
                results[by_code[code]].append(entry)
            else:
                other.append(entry)
    return dict(controls={label:dict(pattern=plan[label],
                     status=("no match" if not hits else "single candidate" if len(hits)==1 else "ambiguous"),
                     fields=hits) for label,hits in results.items()},other_changes=other)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path,help="JSON object mapping UI labels to distinct binary strings")
    parser.add_argument("captures",type=Path,nargs="+",help="baseline, unchanged, rounds in order, restore")
    args=parser.parse_args()
    try:
        paths=[p.resolve() for p in args.captures]
        check(len(set(paths))==len(paths),"each capture must have its own path")
        plan=json.loads(args.plan.read_text(encoding="utf-8-sig"))
        print(json.dumps(match(plan,[sample(p) for p in paths]),indent=2))
    except (ValueError, OSError, struct.error, zipfile.BadZipFile) as exc:
        parser.exit(1,str(exc)+"\n")
