"""Find fields that change then return across A/B/A copies of one profile store."""
from pathlib import Path
import argparse, struct
import json
import re
from decode import MATCH, check, read, show


def isolate(paths):
    name = paths[0].name
    check(MATCH.fullmatch(name) and re.search(r"\.b[01]?$",name), "expected one profile binary name")
    tables = []
    for path in paths:
        check(path.name == name, "use the same filename in all three directories")
        check(0 < path.stat().st_size <= 1048576, "unexpected file size")
        rows, _ = read(name, path.read_bytes(), "Input")
        tables.append({(r["section"],r["key"],r["tag"]): r for r in rows})
    check(tables[0].keys() == tables[1].keys() == tables[2].keys(), "record set changed, examine full dumps")
    result = dict(file=name,records=len(tables[0]),reversible=[],other_changes=[])
    for k in tables[0]:
        x,y,z = (t[k] for t in tables)
        check(len({(r['A'],r['B'],r['tag']) for r in (x,y,z)})==1, "descriptors changed, examine full dumps")
        if x['raw_le']==y['raw_le']==z['raw_le']:
            continue
        if x["raw_le"]==z["raw_le"]:
            result["reversible"].append(dict(section=k[0],key=k[1],tag=k[2],values=list(map(show,(x,y,z))),label=x["label"],
                                             evidence=x["evidence"],offsets=[x["offset"],y["offset"],z["offset"]]))
        else:
            result["other_changes"].append(k[1] if sum(t[1]==k[1] for t in tables[0])==1 else list(k))
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths",type=Path,nargs=3,help="same named file in separate A, B and return-to-A directories")
    args=parser.parse_args()
    try:
        print(json.dumps(isolate(args.paths),indent=2))
    except (ValueError,OSError,IndexError,struct.error) as exc:
        parser.exit(1,"Stopped: "+str(exc)+"\n")
