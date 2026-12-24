"""Private experiment planner and subfield comparison. Never opens a live path automatically."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import struct
import zipfile

from match_controls import match, sample, series
from read_player import check


def plan(labels):
    """Smallest constant-weight design with two or more positive trials per label."""
    check(isinstance(labels,list) and 1<=len(labels)<=64 and
          all(isinstance(s,str) and s.strip() for s in labels) and len(set(labels))==len(labels),
          "provide 1–64 distinct UI path strings")
    for n in range(4,13):
        codes=list(combinations(range(n),n//2))
        if len(codes)>=len(labels):
            break
    counts=[0]*n
    result={}
    for label in labels:
        chosen=min(codes,key=lambda code:sum(counts[j] for j in code))
        codes.remove(chosen)
        for j in chosen:
            counts[j]+=1
        result[label]="".join("1" if j in chosen else "0" for j in range(n))
    return result


def details(patterns,captures):
    report=match(patterns,captures)
    targets={v:k for k,v in patterns.items()}
    report["subfields"]=[]
    report["reorders"]=[]
    def compare(name,key,unit,values):
        if len(set(values))==1:
            return
        code=series([dict(raw_le=v) for v in values])
        report["subfields"].append(dict(file=name,key=key,unit=unit,values=values,
                                          pattern=code,candidate=targets.get(code)))
    for name in sorted(captures[0]):
        tables=[c[name][0] for c in captures]
        for key,r in tables[0].items():
            if r["kind"] not in ("u8","word32","i32","opaque8","opaque16"):
                continue
            raw=[bytes.fromhex(t[key]["raw_le"]) for t in tables]
            if len(set(raw))==1:
                continue
            if name.endswith(".cdb") or name.endswith(".kb"):
                continue
            for i in range(len(raw[0])*8):
                compare(name,key,f"bit {i} LSB0",[(v[i//8]>>(i%8))&1 for v in raw])
            if r["kind"].startswith("opaque"):
                for j in range(len(raw[0])*2):
                    compare(name,key,f"nibble {j} low first",[(v[j//2]>>(4*(j%2)))&15 for v in raw])
        if not name.startswith(("favoritesettings.","settingspresets.")):
            continue
        seq=[[r["value"] for r in t.values() if r["kind"]=="u64 token"] for t in tables]
        counts=[Counter(s) for s in seq]
        for i in range(1,len(seq)):
            if counts[0]==counts[i] and seq[0]!=seq[i]:
                report["reorders"].append(dict(file=name,capture=i,relative_to=0))
        for tok in sorted(set().union(*counts)):
            if not int(tok,16):
                continue
            compare(name,tok,"occurrence count",[c[tok] for c in counts])
            if name.startswith("settingspresets.") and all(c[tok]==1 for c in counts):
                codes=[]
                for table in tables:
                    key=next(k for k,r in table.items()if r["kind"]=="u64 token" and r["value"]==tok)
                    codes.append(table[key[:-2]+"code"]["value"])
                compare(name,tok,"code for unique token",codes)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schedule",type=Path,help="JSON list of UI paths to plan, or JSON object of paths to codes to compare")
    ap.add_argument("captures",nargs="*",type=Path)
    args=ap.parse_args()
    try:
        data=json.loads(args.schedule.read_text(encoding="utf-8-sig"))
        paths=[p.resolve() for p in args.captures]
        check(len(set(paths))==len(paths),"use independent capture paths")
        result=details(data,[sample(p) for p in paths]) if paths else plan(data)
        print(json.dumps(result,indent=2))
    except (ValueError, OSError, struct.error, zipfile.BadZipFile) as exc:
        ap.exit(1,"Stopped: "+str(exc)+"\n")
