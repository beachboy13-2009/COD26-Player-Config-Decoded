"""Traceable joins. No historical UI entry is a current enum definition."""
from collections import defaultdict
import csv
import re
import struct

from descriptors import fold
from identifiers import HERE, NAMES, OPTIONS, profile_id


def read_tables():
    keys=defaultdict(dict)
    with (HERE/"historical.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            ident=r["id"]
            if ident not in NAMES:
                raise ValueError("unregistered legacy menu "+ident)
            k=(r["menu_key"],r["choices"])
            keys[ident].setdefault(k,set()).update(r["sources"].split(","))
    menus={i:[dict(key=k,choices=c.split("|") if c else [],sources=sorted(v))
              for (k,c),v in entries.items()] for i,entries in keys.items()}
    links={}
    with (HERE/"links.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            if r["id"] not in NAMES or r["token"] not in OPTIONS or r["token"] in links:
                raise ValueError("unregistered or duplicate token relationship")
            links[r["token"]]=dict(id=r["id"],source=r["source"],name=NAMES[r["id"]]["name"])
    return menus,links


MENUS, LINKS=read_tables()


def historical(r):
    # Menu paths tied to the main field only. Exclude overloaded types and scopes.
    ident=r["field_id"]
    if not r["identifier_match"] or ident not in MENUS or r["file"]!="g.cod26.1.0.b":
        return
    types=[s for s in NAMES[ident]["schemas"].split(",") if s.startswith("26M/")]
    if len(types)>1 and r["kind"]!="bool":
        return
    r["historical_menu"]=MENUS[ident]


def text_defaults(r):
    """Test range endpoints and enum ordinals without assuming list order is complete."""
    k=r["text_type"]
    found=r.setdefault("default_candidates",[])
    def add(raw,v,ty):
        h=raw.hex()
        if fold(raw)==r["B"] and all(m.get("hex")!=h for m in found):
            found.append(dict(value=v,hex=h,encoding=ty))
    if "limits" in r:
        lo,hi=r["limits"]
        fmt="<f" if k=="f32" else "<i"
        for v in (lo,hi):
            try:
                add(struct.pack(fmt,v),v,k)
            except (OverflowError,struct.error):
                pass
        if r["name"]=="MicThreshold" and k=="f32":
            for db in range(-100,1):
                x=10**(db/20)
                add(struct.pack("<f",x),x,"f32 amplitude grid")
        for m in found:
            m["within_printed_range"]=lo<=m["value"]<=hi
    elif k in ("enum","text"):
        if r["B"]==fold(b""):
            add(b"","","empty")
        elif not found:
            for j in range(32):
                for fmt in ("B","I"):
                    add(struct.pack("<"+fmt,j),j,"index"+str(8*struct.calcsize(fmt)))


def normalize(v):
    return re.sub("[^a-z0-9]","",v.lower())


def text_binary(tables,selected,profiles,texts):
    """Match old and new stores in either direction. Never assign a name by coincidence."""
    result=[]
    for group in sorted({g for g,n in tables}):
        old=[]
        for (g,n),rows in tables.items():
            if group==g and "cod25" in n and re.search(r"\.(?:b|txt)[01]$",n):
                if selected.get((g,re.sub(r"(?:b|txt)[01]$","",n)))==int(n[-1]):
                    old.extend(rows)
        current=[r for name in profiles+texts for r in tables.get((group,name),[])]
        for source,target in ((old,current),(current,old)):
            by_schema=defaultdict(list)
            by_name=defaultdict(list)
            for r in target:
                if "section" not in r:
                    continue
                by_schema[r["scope"],r["kind"],r["A"],r["B"]].append(r)
                if r["identifier_match"]:
                    by_name[normalize(r["name"])].append(r)
            for t in source:
                if t["kind"]!="text":
                    continue
                kind="string" if t["text_type"] in ("enum","text") else t["text_type"]
                sig=by_schema[t["scope"],kind,t["A"],t["B"]]
                named=by_name[normalize(t["name"])]
                for r in named+[q for q in sig if q not in named]:
                    if kind=="f32":
                        try:
                            same=struct.pack("<f",float(t["value"])).hex()==r["raw_le"]
                        except (ValueError,OverflowError,struct.error):
                            same=False
                    else:
                        same=t["value"].lower()==str(r["value"]).lower()
                    if r not in named and (not same or len(sig)!=1):
                        continue
                    result.append(dict(set=group,text=t["file"],assignment=t["key"],profile=r["file"],
                                       key=r["key"],section=r["section"],tag=r["tag"],name=r["name"],
                                       normalized_name=r in named,typed_signature=r in sig,
                                       signature_multiplicity=len(sig),value_equal=same))
    return result


def splash_profile(token, profiles):
    """Candidate crosswalk only. Never convert a preset byte into a profile value."""
    name = OPTIONS.get(token, {}).get("option", "")
    if not name.startswith(("splashes_callout_category_", "splashes_update_category_")):
        return None
    prefix, topic = name.split("_category_", 1)
    mode = "mp" if topic == "downs_mp" else "wz"
    topic = topic.removesuffix("_mp").removesuffix("_wz")
    suffix = "" if topic == "circle_movement" else "_" + mode
    candidate = prefix + "_" + topic + "_setting" + suffix
    ident = profile_id(candidate)
    for row in profiles:
        if (row.get("name") == candidate and row.get("key") == ident + "@0"
                and row.get("kind") == "i32" and row.get("section") == 1
                and row.get("file") in ("g.cod26.1.0.b", "g.cod25.1.0.b0", "g.cod25.1.0.b1")
                and row.get("A") == (53673 if mode == "mp" else 60079)
                and row.get("B") == 7764):
            return dict(name=candidate, id=ident, file=row["file"], key=row["key"],
                        evidence="candidate", section=1)
    return None
