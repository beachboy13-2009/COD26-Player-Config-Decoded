"""Independently check the exported byte ledger against supplied copies. No file writes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import zipfile

from decode import check
from descriptors import fold
from identifiers import profile_id
from read_player import FILES, PROFILES, TEXTS, val
from reference import inputs, identity


def check_rows(raw,rows,sections):
    check(bool(rows),"missing rows")
    if sections:
        buf=bytearray()
        section=0
        seen=set()
        for r in rows:
            check(1<=r["section"]<=sections and r["section"]>=section,"section order")
            while r["section"]>section:
                if section:
                    buf.extend(bytes(4))
                buf.append(1)
                section+=1
            check(identity(r) not in seen,"duplicate profile row")
            seen.add(identity(r))
            check(len(buf)==r["record_offset"],"header offset")
            check(r["key"]==r["field_id"]+"@"+str(r["scope"]),"ID and scope")
            if r["identifier_match"]:
                check(profile_id(r["name"])==r["field_id"],"spelling mismatch")
            buf.extend(struct.pack("<IBHHBB",int(r["field_id"],16),r["scope"],r["A"],r["B"],
                                   int(r["tag"],16),r["length"]))
            check(len(buf)==r["offset"],"profile value offset")
            payload=bytes.fromhex(r["raw_le"])
            check(len(payload)==r["length"],"profile value length")
            if r["kind"]=="f32":
                check(struct.pack("<f",float(val(r)))==payload,"float rounding")
            elif r["kind"]=="string":
                check(r["value"].encode("latin1")+bytes(1)==payload,"string bytes")
            elif r["kind"].startswith("opaque"):
                check(bytes.fromhex(r["value"])==payload,"packed bytes")
            else:
                check(int(r["value"]).to_bytes(len(payload),"little",signed=r["kind"]=="i32")==payload,
                      "integer bytes")
            buf.extend(payload)
        buf.extend(bytes(4)+(bytes([1])+bytes(4))*(sections-section))
        check(raw==buf,"profile reconstruction")
    elif rows[0]["kind"]=="text":
        lines=raw.splitlines()
        assignments={i+1 for i,l in enumerate(lines) if not l.startswith(b"//") and b" = " in l}
        check(assignments=={r["line"] for r in rows} and len(rows)==len(assignments),"assignment count")
        for r in rows:
            line=lines[r["line"]-1]
            check(line.decode("utf-8")==r["raw_line"],"text line")
            check(r["value"].encode().hex()==r["raw_le"],"text encoding")
            check(line.startswith((r["key"]+";"+str(r["A"])+";"+str(r["B"])+" = "+r["value"]).encode()),
                  "text key or descriptors")
    else:
        check(raw==b"".join(bytes.fromhex(r["raw_le"]) for r in rows),"container reconstruction")
    for r in rows:
        check(raw[r["offset"]:r["offset"]+r["length"]].hex()==r["raw_le"],"raw value offset")
        for m in r.get("default_candidates",[]):
            check(fold(bytes.fromhex(m["hex"]))==r["B"],"descriptor mismatch")


def validate(root,out):
    doc=json.loads((out/"COD26-Field-Map.json").read_text(encoding="utf-8"))
    items={(f["set"],f["file"]):f for f in doc["files"]}
    tables=defaultdict(list)
    for r in doc["rows"]:
        tables[r["set"],r["file"]].append(r)
    seen=set()
    for g,n,data in inputs(root):
        k=g,n
        check(k in items and k not in seen,"file inventory")
        seen.add(k)
        f=items[k]
        check(len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"],"source bytes")
        check(len(tables[k])==f["rows"],"per-file count")
        check_rows(data,tables[k],f["sections"])
    check(seen==set(items)==set(tables) and len(seen)==len(doc["files"]),"file coverage")
    text=(out/"COD26-Reference.txt").read_text(encoding="utf-8")
    unresolved=(out/"COD26-Unresolved.txt").read_text(encoding="utf-8")
    sections=text.split("// "+"="*76+"\n")
    check(len(sections)==1+2*len(FILES),"printed sections")
    for i,n in enumerate(FILES):
        check(n in sections[2*i+1],"wrong store heading")
        lines=Counter(l.split("   // ",1)[0] for l in sections[2*i+2].splitlines()
                      if " = " in l and not l.startswith("//"))
        for r in tables[doc["current"],n]:
            key=r["key"]
            if n in PROFILES:
                if r["name_status"] in ("candidate","unidentified"):
                    check(key in unresolved,"missing open ID")
                    key="Unknown_"+key
                else:
                    key=r.get("ui_alias",r["name"])+"@"+str(r["scope"])
            line=key+" = "+(val(r) if n in PROFILES+TEXTS else str(r["value"]))
            check(lines[line]>0,"missing or changed printed value in "+n+" "+key)
            lines[line]-=1
    return len(seen),len(doc["rows"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        files,rows=validate(args.input,args.output)
        print("Validated",files,"sources and",rows,"rows, including the current printed assignments.")
    except (ValueError,OSError,struct.error,zipfile.BadZipFile,KeyError) as exc:
        parser.exit(1,"Stopped: "+str(exc)+"\n")
