"""Offline COD25/26 player settings reader, Python 3.9+. No network or game writes."""
from pathlib import Path, PurePosixPath
import argparse, csv, hashlib, json, math, re, struct, zipfile, zlib
from labels import annotate
from identifiers import lookup, option_name, OPTIONS

MATCH = re.compile(r"(?:g\.cod2[56](?:\.pm)?\.1\.0(?:\.l)?\.(?:b[01]?|m)|s\.1\.0\.cod25\.m|keybinds\.cod2[56]\.kb|(?:favoritesettings|colorpreset|settingspresets)\.cod2[56]\.2\.cdb)$")
FIELDS = ("set","file","offset","key","kind","value","label","group","evidence","note","record_offset","scope","A","B","tag","length","section","raw_le")
TYPES={1:("bool","B"),3:("u8","B"),6:("i32","i"),7:("word32","I"),8:("f32","f")}
PRESETS={
    "25":[(38,5),(84,15),(311,10),(402,39),(754,42),(1135,25),(1361,10),(1452,10)],
    "26":[(38,6),(93,27),(338,30),(612,25),(838,10),(929,10)]
}


def check(test, msg):
    if not test:
        raise ValueError(msg)


def inputs(root):
    def ok(name):
        return MATCH.fullmatch(PurePosixPath(name).name)
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if p.is_file() and not p.is_symlink() and ok(p.name):
                check(0 < p.stat().st_size <= 1048576, "unexpected file size")
                yield p.relative_to(root).as_posix(), p.read_bytes()
    elif root.is_file() and ok(root.name):
        check(0 < root.stat().st_size <= 1048576, "unexpected file size")
        yield root.name,root.read_bytes()
    else:
        with zipfile.ZipFile(root) as z:
            for f in sorted(z.infolist(),key=lambda x:x.filename):
                name=f.filename.replace(chr(92),"/")
                if not f.is_dir() and ok(name):
                    check(0 < f.file_size <= 1048576, "unexpected member size")
                    yield name,z.read(f)


def cohort(path):
    p=PurePosixPath(path).parts
    if "2026-12-12-intact" in p: return "Dec12"
    if any(part.startswith("october-era-") and part.endswith(".CoD.Settings") for part in p):
        return "OctLoose" if "settings-root" in p else "Oct"
    if "live" in p and "players" in p: return "Live"
    return "Input"


def read(name, data, source):
    check(data and (any(data) or name.endswith(".m")), name+" is empty or all zero")
    rows,parts=[],[]
    def add(offset, key, kind, value, size, label, group="Container", evidence="Layout", note="", **more):
        raw = data[offset:offset+size]
        check(len(raw)==size,"short value")
        r=dict(set=source,file=name,offset=offset,key=key,kind=kind,value=value,
               label=label,group=group,evidence=evidence,note=note,length=size,raw_le=raw.hex(),**more)
        rows.append(r)
        return r
    def blob(start,end,label,kind="bytes",note=""):
        if end>start:
            add(start,"bytes."+str(start),kind,data[start:end].hex(),end-start,label,note=note)
            parts.append(data[start:end])
    def scalar(pos,fmt,key,label,kind="integer",note="",evidence="Layout"):
        value,=struct.unpack_from("<"+fmt,data,pos)
        enc=struct.pack("<"+fmt,value)
        parts.append(enc)
        show=f"0x{value:016X}" if fmt=="Q" else value
        add(pos,key,kind,show,len(enc),label,note=note,evidence=evidence)
    section=0
    if re.search(r"\.b[01]?$",name):
        seen=set()
        p=0
        while p<len(data):
            check(data[p]==1,"invalid section marker")
            section+=1
            parts.append(bytes([1]))
            p+=1
            while True:
                ident,=struct.unpack_from("<I",data,p)
                if not ident:
                    parts.append(bytes(4))
                    p+=4
                    break
                scope,a,b,tag,n=struct.unpack_from("<BHHBB",data,p+4)
                key=f"{ident:08X}@{scope}"
                check((section,key,tag) not in seen,"duplicate section, ID, scope and tag")
                seen.add((section,key,tag))
                payload=data[p+11:p+11+n]
                check(n>0 and len(payload)==n,"invalid size")
                if tag in TYPES:
                    kind,fmt=TYPES[tag]
                    val,=struct.unpack("<"+fmt,payload)
                    check(math.isfinite(val),"non-finite scalar")
                    if tag==1:
                        check(val in (0,1),"invalid boolean")
                        val=bool(val)
                    encoded=struct.pack("<"+fmt,val)
                elif tag==9:
                    check(payload[-1]==0,"missing string terminator")
                    kind="string"
                    val=payload[:-1].decode("latin1")
                    encoded=val.encode("latin1")+bytes(1)
                elif (tag,n) in ((10,16),(11,8)):
                    kind="opaque"+str(n)
                    val=payload.hex()
                    encoded=bytes.fromhex(val)
                else:
                    raise ValueError(f"{name} unknown tag {tag:02X} length {n} at {p}")
                entry = lookup(name,section,key,kind)
                if entry:
                    info=("Profile","Candidate" if entry["evidence"]=="lexical" else "Identifier",entry["name"],"FNV-1a name match. Evidence: "+entry["evidence"])
                elif section == 1 and name == "g.cod26.1.0.b" and key == "86F953E6@1" and kind=="f32":
                    info=annotate(key,kind,val,a,name)
                else:
                    info=("Other","Token" if kind=="string" else "Unassigned","Stored choice" if kind=="string" else "Unassigned field","No compatible name.")
                add(p+11,key,kind,val,n,*label_order(info),
                    scope=scope,A=a,B=b,tag=f"0x{tag:02X}",record_offset=p,section=section)
                parts.extend((struct.pack("<IBHHBB",ident,scope,a,b,tag,n),encoded))
                p+=11+n
        check(bool(rows),"no profile records")
    elif name.endswith(".m"):
        check(data in (bytes(2),bytes([1,1])),"unexpected slot marker")
        scalar(0,"B","slot","Selected COD25 slot","u8","Matches the supplied slot convention.")
        scalar(1,"B","repeat","Repeated marker","u8")
    elif name.endswith(".kb"):
        check(len(data)==9 and data[:4]==b"codk","only nine-byte codk headers supported")
        blob(0,4,"Magic · codk","magic")
        scalar(4,"I","version","Version","u32")
        scalar(8,"B","tail","Final byte","u8","Zero here. No payload follows. Does not rule out bindings elsewhere.")
    else:
        magic,ver,length,crc=struct.unpack_from("<4sIII",data)
        check(magic==b"lddc" and ver==2 and length==len(data)-16,"unsupported lddc header")
        check(zlib.crc32(data[16:])==crc,"bad payload CRC")
        blob(0,4,"Magic · lddc","magic")
        scalar(4,"I","version","Version","u32")
        scalar(8,"I","length","Payload byte count","u32")
        scalar(12,"I","crc","Payload CRC32 · verified","u32")
        check(data[16:19]==b"vs"+bytes([8]),"unrecognized inner prefix")
        blob(16,38,"Inner prefix · preserved","bytes","Observed 22-byte preamble. Internal meaning unknown.")
        title="25" if "cod25" in name else "26"
        if name.startswith("favoritesettings"):
            check(len(data)==519,"unrecognized favorites shape")
            for j in range(60):
                scalar(38+8*j,"Q",f"favorite.{j+1:02}","Favorite slot "+str(j+1),"u64 token",
                       "Structural 8-byte candidate. Zero means an all-zero slot. See option dictionary for matching slugs.","Inferred")
            scalar(518,"B","tail","Final byte","u8","Meaning unknown.")
        elif name.startswith("settingspresets"):
            check(len(data)=={"25":1543,"26":1020}[title],"unrecognized presets shape")
            blocks=PRESETS[title]
            for idx,(offset,num) in enumerate(blocks,1):
                end=blocks[idx][0] if idx<len(blocks) else len(data)
                for j in range(num):
                    pos=offset+9*j
                    key=f"block.{idx}.slot.{j+1:02}"
                    scalar(pos,"Q",key+".id","Preset token","u64 token",
                           "Inferred 9-byte row. Block boundaries are positional. Keep the original offsets.","Inferred")
                    scalar(pos+8,"B",key+".code","Paired code","u8",
                           "Unknown meaning. A zero code can accompany a populated token.","Inferred")
                blob(offset+9*num,end,f"Gap or trailer after block {idx}",note="Retained without assuming padding.")
        else:
            check(len(data)=={"25":117,"26":129}[title],"unrecognized color preset shape")
            for j in range(38,len(data)):
                scalar(j,"B",f"color.byte.{j-38:02}","Color payload byte","u8",
                       "Byte index from payload start after prefix. See layouts.py for the archive projection.")
    for row in rows:
        if row["kind"]=="u64 token" and option_name(row["value"][2:]):
            token=row["value"][2:]
            row.update(label=option_name(token),evidence="Option ID" if token in OPTIONS else "Historical category",
                       note="UI token or historical category. Code meaning independent.")
    check(b"".join(parts)==data,"byte reconstruction failed")
    return rows,section


def label_order(info):
    group,tier,label,note=info
    return label,group,tier,note


def show(r):
    v=r["value"]
    if isinstance(v,float):return format(v,".7g")
    if not isinstance(v,str):return json.dumps(v)
    if r["kind"]=="string":return json.dumps(v,ensure_ascii=False)
    return v


def csvfile(p,fields,rows):
    with p.open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        for r in rows:
            out=dict(r)
            if "value" in out and isinstance(out["value"],str) and out["value"].startswith(("=","-","+","@","\t","\r")):
                out["value"]="'"+out["value"]
            writer.writerow(out)


def export(root,out):
    check(not out.exists(),"choose a new output directory")
    files={}
    manifest=[]
    for path,data in inputs(root):
        name=PurePosixPath(path).name
        source=cohort(path)
        check((source,name) not in files,"duplicate filename in one set. Use one account per run.")
        check(len(files)<400,"too many files")
        rows,sections=read(name,data,source)
        files[source,name]=rows
        manifest.append(dict(set=source,file=name,bytes=len(data),sections=sections,rows=len(rows),
                             sha256=hashlib.sha256(data).hexdigest(),reconstructed=True))
    check(files,"no recognized non-text player files")
    out.mkdir(parents=True)
    allrows=[]
    for (source,name),rows in files.items():
        dest=out/"readable"/source
        dest.mkdir(parents=True,exist_ok=True)
        lines=[f"# {source} / {name}", "# Decoded reference only. Offsets refer to values in this exact file.",
               "# ID@scope or slot | value | type | offset | A / B | label | confidence"]
        for r in rows:
            ab=f"{r['A']} / {r['B']}" if "A" in r else "-"
            lines.append(" | ".join((r["key"],show(r),r["kind"],str(r["offset"]),ab,r["label"],r["evidence"])))
        (dest/(name+".txt")).write_text("\n".join(lines)+"\n",encoding="utf-8")
        allrows.extend(rows)
    csvfile(out/"inventory.csv",list(manifest[0]),manifest)
    csvfile(out/"all-fields.csv",FIELDS,allrows)
    csvfile(out/"sensitivity.csv",FIELDS,[r for r in allrows if r["group"] in
        ("Sensitivity","Motion","Zoom","Investigate","Timing","Deadzone","Camera","Input") or r["kind"]=="f32"])
    (out/"decoded.json").write_text(json.dumps(dict(files=manifest,rows=allrows),ensure_ascii=False,indent=1),encoding="utf-8")
    print(f"{len(files)} files verified, {len(allrows)} rows, {sum('section' in r for r in allrows)} profile records.")
    return files


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path,help="Research ZIP, unpacked tree, or one copied player file or folder")
    ap.add_argument("output",type=Path,help="New directory outside the game")
    args=ap.parse_args()
    try:
        export(args.input,args.output)
    except (ValueError, OSError, struct.error, zipfile.BadZipFile) as exc:
        ap.exit(1,"Stopped: "+str(exc)+"\n")
