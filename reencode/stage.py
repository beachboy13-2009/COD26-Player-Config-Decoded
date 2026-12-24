"""Build and verify a new private test ZIP from a copied COD26 ZIP. No installation command."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import struct
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"decoder"))
from decode import check, read, cohort
from read_player import FILES, PROFILES, TEXTS, EXTRA, val
from reference import parse_text
from catalog import load_extra

LEGACY="cod26-staging-v1"
VERSION="cod26-staging-v2"
MAX=1048576


def fingerprint(data):
    return sha256(data).hexdigest()


def read_snapshot(path,selection=None,*,profiles_only=False):
    """Only named members are read. Never extract supplied paths."""
    items={}
    parents={}
    required=PROFILES if profiles_only else FILES
    with zipfile.ZipFile(path) as z:
        for f in z.infolist():
            key=f.filename.replace(chr(92),"/")
            name=PurePosixPath(key).name
            if f.is_dir() or name not in required:
                continue
            g=cohort(key)
            if selection and g!=selection:
                continue
            if profiles_only:
                parent=PurePosixPath(key).parent
                check(parents.setdefault(g,parent)==parent,"donor profiles span multiple folders")
            bucket=items.setdefault(g,{})
            check(name not in bucket and 0<f.file_size<=MAX,"unexpected size or duplicate "+name)
            bucket[name]=z.read(f)
    check(bool(items),"no matching copied COD26 stores")
    if selection is None and "Live" in items and ("Dec12" in items or "Oct" in items):
        raise ValueError("multiple snapshots, select --snapshot Live or --snapshot Dec12")
    check(len(items)==1,"select one snapshot only")
    g,data=next(iter(items.items()))
    check(set(data)==set(required),"missing stores: "+", ".join(sorted(set(required)-set(data))))
    return g,data


def parse_store(name,raw):
    check(0<len(raw)<=MAX,"invalid store length")
    if name in TEXTS:
        return parse_text(name,raw,"Input"),0
    return read(name,raw,"Input")


def identity(r):
    return (r["file"],r.get("section",0),r["key"],r.get("text_type",r["kind"]))


def load_rules():
    rules={}
    with (HERE/"controls.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            k=(r["file"],int(r["section"]),r["key"],r["kind"])
            check(k not in rules and k[0] in PROFILES+TEXTS,"invalid or duplicate control")
            check("cloud" not in k[2].lower() and "hold_melee" not in r["domain"],"protected control")
            rules[k]=r
    return rules


ORIGINAL=load_rules()
EXTRA_RULES,DONOR_RULES=load_extra(ORIGINAL)
RULES={**ORIGINAL,**EXTRA_RULES}


def display(r):
    return r["value"] if r["kind"]=="string" or r.get("text_type")=="text" else val(r)


def inspect(data,version=VERSION):
    check(version in (LEGACY,VERSION),"unsupported sheet version")
    rules=ORIGINAL if version==LEGACY else RULES
    controls=[]
    for name in FILES:
        rows,_=parse_store(name,data[name])
        for r in rows:
            ident=identity(r)
            rule=rules.get(ident)
            if not rule or (r["A"],r["B"])!=(int(rule["A"]),int(rule["B"])):
                continue
            # An observed text rule supplies the whole list, so the row must carry no engine comment.
            if name in TEXTS and ((r["hint"] if rule["basis"]=="observed" else rule["domain"]!=(r["hint"] or "boolean"))
                                  or "DO NOT MODIFY" in r["note"].upper()):
                continue
            controls.append(dict(file=name,section=ident[1],key=r["key"],kind=ident[3],
                                 label=rule["label"],basis=rule["basis"],domain=rule["domain"],
                                 current=display(r),new=None))
    return dict(format=version,source={n:fingerprint(data[n]) for n in FILES},controls=controls)


def payload(r,v):
    """One binary payload. The parser and rules have checked the source signature."""
    k=r["kind"]
    if k=="bool":
        check(type(v) is bool,"expected true or false")
        return bytes([int(v)])
    if k=="i32":
        check(type(v) is int and -2147483648<=v<2147483648,"expected signed 32-bit integer")
        return struct.pack("<i",v)
    if k=="f32":
        check(type(v) in (float,int) and math.isfinite(v),"expected finite number")
        return struct.pack("<f",v)
    if k=="string":
        check(type(v) is str and all(32<=ord(c)<127 for c in v),"expected printable token")
        b=v.encode("ascii")+b"\0"
        check(len(b)<=255,"token too long")
        return b
    raise ValueError("unsupported payload")


def replacement(r,v):
    spec=RULES[identity(r)]
    k=spec["kind"]
    text=r["kind"]=="text"
    if k in ("string","enum","text"):
        check(type(v) is str and spec["domain"].startswith("one of ") and
              v in spec["domain"][7:].split(", "),"unlisted choice for "+r["key"])
    elif k=="bool":
        check(type(v) is bool,"expected a JSON boolean")
    else:
        check(k in ("f32","i32") and type(v) in (float,int) and math.isfinite(v),"invalid scalar")
        check(k!="i32" or type(v) is int,"expected integer")
        lo,hi=map(float,spec["domain"].split(" to "))
        check(lo<=v<=hi,"outside declared test bounds for "+r["key"])
    if not text:
        return payload(r,v)
    if k=="f32":
        # The native decimal precision is part of each printed control.
        s=r["value"]
        places=len(s.partition(".")[2])
        check(0<places<=9 and "e" not in s.lower(),"unsupported decimal format")
        rendered=format(v,"."+str(places)+"f")
        check(float(rendered)==v,"extra decimal places for "+r["key"])
    elif k=="bool":
        check(r["value"] in ("true","false"),"unsupported boolean spelling")
        rendered=str(v).lower()
    else:
        rendered=str(v)
    return rendered.encode("utf-8")


def patch_store(name,raw,updates):
    """Reparse, splice from the end, verify all fields, reverse from fresh offsets."""
    rows,count=parse_store(name,raw)
    spans=[]
    desired={}
    for r in rows:
        ident=identity(r)
        old=bytes.fromhex(r["raw_le"])
        new=updates.get(ident,old)
        check(ident not in desired,"duplicate identity")
        desired[ident]=new
        if new==old:
            continue
        p=r["offset"]
        check(raw[p:p+len(old)]==old,"invalid source position")
        if name in PROFILES:
            check(r["kind"]=="string" or len(new)==len(old),"fixed width required")
            check(1<=len(new)<=255,"invalid profile payload length")
            p-=1
            old=bytes([len(old)])+old
            new=bytes([len(new)])+new
        else:
            check(name in TEXTS,"container editing unsupported")
        spans.append((p,old,new,ident))
    check(updates.keys()<=desired.keys(),"target missing from source")
    buf=bytearray(raw)
    for p,old,new,_ in reversed(spans):
        check(buf[p:p+len(old)]==old,"overlapping spans")
        buf[p:p+len(old)]=new
    result=bytes(buf)
    after,count2=parse_store(name,result)
    check(count==count2 and len(rows)==len(after),"layout drift")
    positions={}
    for before,r in zip(rows,after):
        ident=identity(r)
        check(ident==identity(before) and all(r.get(k)==before.get(k)
              for k in ("A","B","tag","hint","note","line")),"metadata drift")
        check(bytes.fromhex(r["raw_le"])==desired[ident],"unexpected value after reparse")
        positions[ident]=r["offset"]-int(name in PROFILES)
    for _,old,new,ident in reversed(spans):
        p=positions[ident]
        check(buf[p:p+len(new)]==new,"unverified change")
        buf[p:p+len(new)]=old
    check(bytes(buf)==raw,"reverse check failed")
    return result


def canonical(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(",",":"))


def stage(data,sheet):
    check(isinstance(sheet,dict) and isinstance(sheet.get("controls"),list),"invalid sheet")
    expected=inspect(data,sheet.get("format"))
    bare=[]
    changed={}
    for entry in sheet["controls"]:
        check(isinstance(entry,dict) and "new" in entry,"invalid sheet row")
        bare.append(dict(entry,new=None))
    check(canonical(dict(sheet,controls=bare))==canonical(expected),
          "stale input or changed metadata. Generate a fresh sheet and edit only new")
    for e in sheet["controls"]:
        if e["new"] is not None:
            k=(e["file"],e["section"],e["key"],e["kind"])
            changed[k]=e["new"]
    out={}
    report=[]
    for n in FILES:
        rows,_=parse_store(n,data[n])
        changes={}
        for r in rows:
            k=identity(r)
            if k not in changed:
                continue
            encoded=replacement(r,changed.pop(k))
            check(encoded!=bytes.fromhex(r["raw_le"]),"edit has no stored change for "+r["key"])
            changes[k]=encoded
        out[n]=patch_store(n,data[n],changes) if changes else data[n]
        if changes:
            after,_=parse_store(n,out[n])
            for a,b in zip(rows,after):
                if identity(a) in changes:
                    report.append(dict(file=n,section=a.get("section",0),key=a["key"],
                                       kind=identity(a)[3],before=display(a),stored=display(b)))
    check(not changed,"one or more edits not applied")
    manifest=dict(format=sheet["format"],source=sheet["source"],output={n:fingerprint(out[n]) for n in FILES},
                  changes=report,reverse_verified=True,game_acceptance="untested")
    return out,manifest


def reject_duplicates(pairs):
    obj=dict(pairs)
    check(len(pairs)==len(obj),"duplicate JSON key")
    return obj


def load_sheet(path):
    check(path.stat().st_size<=MAX,"oversized sheet")
    return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=reject_duplicates)


def verify_zip(path,data,report):
    with zipfile.ZipFile(path) as z:
        check(Counter(z.namelist())==Counter((*FILES,"audit.json")),"unexpected ZIP members")
        for name in (*FILES,"audit.json"):
            check(z.getinfo(name).file_size<=MAX,"oversize output member")
            expected=canonical(report).encode() if name=="audit.json" else data[name]
            check(z.read(name)==expected,"output mismatch in "+name)


def save(path,raw,check_output):
    # Exclusive creation also fails on an existing symlink. No overwrite option.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_BINARY",0),0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw)
    check_output(path)


def write_bundle(path,data,report):
    check(path.suffix.lower()==".zip","output must be a fresh ZIP")
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.writestr(name,data[name])
        z.writestr("audit.json",canonical(report))
    blob=stream.getvalue()
    verify_zip(io.BytesIO(blob),data,report)
    save(path,blob,lambda f:verify_zip(f,data,report))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for op in ("sheet","build","verify"):
        p=sub.add_parser(op)
        p.add_argument("source",type=Path,help="private copied ZIP")
        p.add_argument("sheet",type=Path)
        if op!="sheet":
            p.add_argument("bundle",type=Path)
        p.add_argument("--snapshot",choices=("Live","Dec12","Input"))
    args=parser.parse_args()
    try:
        check(args.source.is_file() and args.source.suffix.lower()==".zip","supply a copied ZIP")
        check(args.sheet.suffix.lower()==".json","sheet must end in .json")
        g,data=read_snapshot(args.source,args.snapshot)
        if args.command=="sheet":
            obj=inspect(data)
            raw=(json.dumps(obj,indent=2,allow_nan=False)+"\n").encode()
            save(args.sheet,raw,lambda f:check(load_sheet(f)==obj,"sheet readback failed"))
            print(g,len(obj["controls"]),"eligible controls. Edit only new. Keep private.")
            return
        out,report=stage(data,load_sheet(args.sheet))
        if args.command=="build":
            write_bundle(args.bundle,out,report)
        else:
            verify_zip(args.bundle,out,report)
        print(g,len(report["changes"]),"changes verified across 12 stores. Offline only.")
    except (ValueError,KeyError,OSError,TypeError,OverflowError,struct.error,zipfile.BadZipFile) as e:
        parser.exit(1,"Stopped: "+str(e)+"\n")


if __name__=="__main__":
    main()
