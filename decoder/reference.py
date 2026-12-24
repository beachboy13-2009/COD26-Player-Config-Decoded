"""Build a private whole-player configuration and audit trail from copies. Python 3.9+."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import zipfile

from decode import MATCH, check, cohort, read
from read_player import FILES, MAIN, PM, PROFILES, TEXTS, EXTRA, parse, val
from identifiers import HERE, lookup, profile_id
from option_registry import attach, describe, BY_ID
import menu_paths
from descriptors import defaults, fold
from evidence import historical, text_defaults, text_binary
from structures import container, inspect_profile, relatives

TEXT = re.compile(r"(?:g\.cod2[56](?:\.pm)?\.1\.0(?:\.l)?|s\.1\.0\.cod2[56])\.txt[01]?$")
HISTORY = ("Oct","OctLoose","Dec12","Live","Input")
VERIFIED_UI = {
    "3FBBBA5C@1":"HorizontalStickSensitivity","FD578836@1":"VerticalStickSensitivity",
    "93D9F49C@1":"LeftStickMinimum","83680AE9@1":"RightStickMinimum",
    "F83593EA@1":"LeftStickMaximum","F4C4D5B7@1":"RightStickMaximum",
    "23521CC0@1":"LeftTriggerDeadzone","211C4E99@1":"RightTriggerDeadzone",
    "C822F9E4@1":"ADSSensitivityMultiplier","B83B71AB@1":"ADSFocusMultiplier",
    "B8AF9E7F@1":"TacticalStanceMultiplier",
}
CONFLICTS = {
    "11AA03C6@1":"Previously Slide/Dive Delay. Historical ID instead names vehicle camera auto-recentering.",
    "1ECE0A6C@1":"Previously Weapon FOV. The identifier matches VehicleFovScale.",
    "849DEB18@1":"Previously airborne mantle. The identifier matches parachute auto-deploy.",
    "30B3622F@0":"The vendor sprint label conflicts with the armor plate option family.",
    "D950645C@1":"Historical TabletStickSensitivityMultiplier and the location selector field are linked by two menus.",
    "34A5A7BB@0":"The historical mouse value coincides with an orbital camera offset spelling.",
}
REASONS = {
    "verified":"Native text key or individually corroborated control with a matching identifier",
    "high":"Historical identifier match, repeated family, option-token match or crosswalk inference",
    "candidate":"Constructed spelling or semantic lead awaiting independent confirmation",
    "unidentified":"No defensible setting name"
}


def inputs(root):
    def accept(path,size,load):
        name=PurePosixPath(path).name
        if MATCH.fullmatch(name) or TEXT.fullmatch(name):
            check(0<size<=1048576,"invalid member size for "+name)
            return cohort(path),name,load()
    if root.is_dir():
        for f in sorted(root.rglob("*")):
            if f.is_file() and not f.is_symlink():
                entry=accept(f.relative_to(root).as_posix(),f.stat().st_size,f.read_bytes)
                if entry:
                    yield entry
    else:
        with zipfile.ZipFile(root) as z:
            for info in z.infolist():
                if not info.is_dir():
                    entry=accept(info.filename.replace(chr(92),"/"),info.file_size,lambda:z.read(info))
                    if entry:
                        yield entry


def text_type(r):
    hint=r["hint"]
    if hint.startswith("one of "):
        r["choices"]=hint[7:].split(", ")
        return "enum"
    if re.fullmatch(r"-?\d+(?:\.\d+)? to -?\d+(?:\.\d+)?",hint):
        typ=float if "." in hint else int
        r["limits"]=list(map(typ,hint.split(" to ")))
        return "f32" if typ==float else "i32"
    if r["value"].lower() in ("true","false"):
        return "bool"
    if r["A"]==29045 and r["value"].isdigit():
        return "word32"
    return "text"


def parse_text(name,raw,group):
    indexed,_=parse(name,raw,group)
    raw_lines=raw.splitlines(keepends=True)
    starts=[0]
    for line in raw_lines:
        starts.append(starts[-1]+len(line))
    for r in indexed.values():
        i=r["line"]-1
        k=r["key"]
        pos=raw_lines[i].index(b" = ")+3
        v=bytes.fromhex(r["raw_le"])
        check(raw_lines[i][pos:pos+len(v)]==v,"text bytes do not match")
        r.update(set=group,file=name,name=k.rsplit("@",1)[0],name_status="verified",
                 evidence="native",scope=int(k.rsplit("@",1)[1]),offset=starts[i]+pos,
                 length=len(v),raw_line=raw_lines[i].decode("utf-8").rstrip("\r\n"))
        r["text_type"]=text_type(r)
        if r["text_type"] in ("i32","f32","bool","word32"):
            probe=dict(r,kind=r["text_type"])
            try:
                v=r["value"]
                if probe["kind"]=="bool":
                    x=v.lower()=="true"
                    fmt="?"
                elif probe["kind"]=="f32":
                    x,fmt=float(v),"f"
                else:
                    x,fmt=int(v),"i" if probe["kind"]=="i32" else "I"
                probe.update(value=x,raw_le=struct.pack("<"+fmt,x).hex())
                r["default_candidates"]=defaults(probe)
            except (ValueError,OverflowError,struct.error):
                r["default_candidates"]=[]
        elif "choices" in r:
            options=[]
            for j,choice in enumerate(r["choices"]):
                for fmt in ("B","I"):
                    if j<256 and fold(struct.pack("<"+fmt,j))==r["B"]:
                        options.append(dict(value=choice,index=j,hex=struct.pack("<"+fmt,j).hex(),encoding="text-list index"+str(8*struct.calcsize(fmt))))
            r["default_candidates"]=options
        text_defaults(r)
    return list(indexed.values())


def identity(r):
    return (r.get("section"),r["key"],r.get("tag",r["kind"]))


def classify(r):
    key=r["key"]
    item=lookup(r["file"],r["section"],key,r["kind"])
    r.update(field_id=key[:8],identifier_match=bool(item),name=None,name_status="unidentified",evidence="no compatible dictionary entry")
    if item:
        r["name"]=item["name"]
        r["evidence"]=item["evidence"]
        r["name_status"]="candidate" if item["evidence"]=="lexical" else "high"
        if r["file"]==MAIN and key=="86F953E6@1" and r["kind"]=="f32":
            r["ui_alias"]="AimResponseCurveSlopeScale"
        if r["file"]==MAIN and key in VERIFIED_UI and r["kind"]=="f32":
            r.update(name_status="verified",ui_alias=VERIFIED_UI[key],verification="Vendor FLOAT_NAMES and supplied SETTINGS_MAP crosswalk. Raw units retained.")
        if r["file"]==MAIN and key in CONFLICTS:
            r["prior_conflict"]=CONFLICTS[key]
    elif r["section"]==1 and r["file"]==MAIN:
        if key=="86F953E6@1" and r["kind"]=="f32":
            r.update(name_status="high",name="AimResponseCurveSlopeScale",evidence="October unique-value crosswalk, UI alias only")
        elif key=="685978DB@0" and r["kind"]=="word32":
            r.update(name_status="candidate",name="Timestamp-like word",evidence="Value and position only")
    attach(r)
    r["label"]=r["name"] or "Unidentified"
    r["note"]="Identifier evidence and UI meaning are separate."


def compare(left,right):
    x={identity(r):r for r in left}
    y={identity(r):r for r in right}
    common=x.keys()&y.keys()
    delta=[]
    for k in y:
        if k not in common:
            continue
        a,b=x[k],y[k]
        changes={p:[a.get(p),b.get(p)] for p in ("A","B","raw_le") if a.get(p)!=b.get(p)}
        if changes:
            delta.append(dict(key=b["key"],section=b.get("section"),kind=b["kind"],changes=changes,
                              old=a["value"],new=b["value"]))
    result=dict(shared=len(common),removed=[k for k in x if k not in y],added=[k for k in y if k not in x],
                value_changes=sum("raw_le" in d["changes"] for d in delta),
                changed_offsets=sum(x[k]["offset"]!=y[k]["offset"] for k in common),
                stable_order=[k for k in x if k in common]==[k for k in y if k in common],changes=delta)
    if any(r["kind"]=="u64 token" for r in left):
        def tokens(rows):
            return Counter(r["value"] for r in rows if r["kind"]=="u64 token" and int(r["value"],16))
        a,b=tokens(left),tokens(right)
        result.update(tokens_in=b-a,tokens_out=a-b)
    return result


def build(root):
    tables={}
    manifest=[]
    selected={}
    for group,name,raw in inputs(root):
        check((group,name) not in tables,"duplicate store in "+group+" / "+name)
        check(len(tables)<400,"too many stores")
        is_text=bool(TEXT.fullmatch(name))
        if is_text:
            rows,sec=parse_text(name,raw,group),0
        else:
            rows,sec=read(name,raw,group)
        if name.endswith(".m"):
            selected[group,name[:-1]]=rows[0]["value"]
        tables[group,name]=rows
        manifest.append(dict(set=group,file=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                             sections=sec,rows=len(rows),validation="parsed assignments and byte positions" if is_text else "byte reconstruction"))
    current="Live" if ("Live",MAIN) in tables else "Input"
    missing=[n for n in FILES if (current,n) not in tables]
    check(not missing,"Missing COD26 stores: "+", ".join(missing))
    constraints=defaultdict(set)
    families=defaultdict(set)
    for (g,n),rows in tables.items():
        for r in rows:
            if "section" in r:
                if r["kind"]=="string":
                    families[r["A"]].add(r["value"])
            elif r["kind"]=="text" and r["hint"]:
                k=(r["scope"],r["A"],"string" if r["text_type"]=="enum" else r["text_type"])
                constraints[k].add(r["hint"])
    for rows in tables.values():
        for row in rows:
            if row["file"] in PROFILES + TEXTS:
                menu_paths.annotate(row)
            if row["kind"] == "text":
                spelling = row["key"].split("@")[0]
                options = [o for o in BY_ID.get(profile_id(spelling), []) if o["profile_option"].lower() == spelling.lower()]
                if options:
                    row["ui_spelling_matches"] = options
    containers=[]
    for (g,n),rows in tables.items():
        if "section" in rows[0]:
            peers=relatives(rows)
            for r in rows:
                classify(r)
                historical(r)
                hist=families[r["A"]] if r["kind"]=="string" else ()
                r["default_candidates"]=defaults(r,hist)
                r["structural"]=inspect_profile(r,peers)
                if hist and r["A"]!=5555:
                    r["observed_family"]=sorted(hist)
                k=(r["scope"],r["A"],r["kind"])
                if k in constraints:
                    r["text_constraint_peers"]=sorted(constraints[k])
        if n.endswith((".cdb",".kb")):
            main=MAIN if "cod26" in n else "g.cod25.1.0.b"+str(selected.get((g,"g.cod25.1.0."),0))
            containers.append(dict(set=g,file=n,**container(n,rows,tables.get((g,main),[]))))
    comparisons=[]
    for a,b in (("Oct","Dec12"),("Dec12","Live"),("Oct","Live"),("OctLoose","Oct")):
        for (g,n),rows in tables.items():
            if g==b and (a,n) in tables:
                comparisons.append(dict(before=a,after=b,file=n,**compare(tables[a,n],rows)))
    joins=[]
    for g,n in tables:
        if "cod25" not in n or not re.search(r"\.(?:b|txt)[01]$",n):
            continue
        if selected.get((g,re.sub(r"(?:b|txt)[01]$","",n)))!=int(n[-1]):
            continue
        old=tables[g,n]
        for new in PROFILES+TEXTS:
            if (g,new) not in tables:
                continue
            newer=tables[g,new]
            if ("section" in old[0]) != ("section" in newer[0]):
                continue
            comparison=compare(old,newer)
            if comparison["shared"]:
                by={identity(r):r for r in newer}
                exact=[r["key"] for r in old if identity(r) in by and all(
                    r[k]==by[identity(r)][k] for k in ("A","B","raw_le"))]
                joins.append(dict(set=g,source=n,target=new,shared=comparison["shared"],
                                  same_schema_and_value=exact,changed=comparison["changes"]))
    return current,tables,dict(files=manifest,history=comparisons,cross_title=joins,containers=containers,
                                text_binary_leads=text_binary(tables,selected,PROFILES,TEXTS),
                                sources=json.loads((HERE/"sources.json").read_text()),confidence=REASONS)

def compact(x):
    return re.sub(r"(-?\d+)\.0+\b",r"\1",x).replace("0.100000","0.1")


def default_text(r):
    matches=r.get("default_candidates",[])
    within=[m for m in matches if m.get("within_printed_range",True)]
    if len(within)==1 and len(matches)>1:
        return str(within[0]["value"])+" (only in-range match)"
    if len(matches)!=1:
        return "ambiguous" if matches else ""
    m=matches[0]
    v=m["value"]
    if isinstance(v,str) and m["encoding"] in ("empty","literal"):
        return json.dumps(v)
    if m["encoding"].startswith("text-list index"):
        return "ordinal #"+str(m["index"])+" (list position suggests "+v+")"
    if m["encoding"].startswith("index"):
        return ("ordinal #" if r["kind"]=="text" else "enum #")+str(v)
    if m["encoding"]=="f32 amplitude grid":
        return format(v,".7g")+" (amplitude grid)"
    return str(v).lower() if isinstance(v,bool) else str(v)


def coverage(rows):
    matched = sum(bool(r["identifier_match"]) for r in rows)
    missing = {r["field_id"] for r in rows if not r["identifier_match"]}
    return (f"Matching spellings   {matched} of {len(rows)} profile records. "
            f"Still open   {len(rows)-matched} records across {len(missing)} IDs.")


def reference(group,tables,audit):
    now={name:tables[group,name] for name in FILES}
    earlier={(g,n):{identity(r):r for r in rs} for (g,n),rs in tables.items() if g in ("Oct","Dec12")}
    binary=[r for n in PROFILES for r in now[n]]
    counts=Counter(r["name_status"] for r in binary)
    lines=["// COD26   /   Player configuration", "// Supplied snapshot   /   "+group,
           "// Private reference. Each file keeps its own order, scopes and values.",
           "// "+str(len(binary))+" profile records and "+str(sum(len(now[n])for n in TEXTS))+" native assignments.",
           "// "+coverage(binary),
           "// Binary names   "+"   •   ".join(f"{counts[k]} {k}" for k in REASONS),
           "// [verified] native or corroborated. [high] inferred. [candidate] a lead only.",
           "// Confidence and spelling are separate. A candidate may lack a matching spelling.",
           "// Unknown_ preserves the original field when no reliable name is available.",
           "// B suggests a default within the tested values. # is a possible zero-based enum index.",
           "// A peers share a descriptor with named text. Their limits are possible constraints.",
           "// Menu paths combine older screenshots and October bundles. Variants need scope checks.",
           "// Candidate and shared paths are unresolved. Menu evidence never changes identifier confidence.",
           "// Registry labels describe a historical UI. List order does not assign stored enum values.",
           "// Question marks mark inferred UI bounds or unresolved labels. UI units may differ from stored units.",
           "// Legacy menu keys and lists are historical, with no assumed current ordering.",
           "// History shows earlier differing values. See the JSON for schema changes and exact bytes.",
           "// No file precedence is assumed. Do not import this reference into the game."]
    put=lines.append
    titles=["Main profile","PM profile","Local profile","PM local profile","Local settings","Account settings",
            "PM local settings","System settings","Favorite settings","Settings presets","Color preset","Keybinds"]
    put("")
    put("// Contents   /   search for the section number and title")
    for j,(n,title) in enumerate(zip(FILES,titles),1):
        put(f"// {j:02}   {title:<21} {n}")
    def history(r):
        diff=[]
        for g in ("Oct","Dec12"):
            old=earlier.get((g,r["file"]),{}).get(identity(r))
            if old and old["raw_le"]!=r["raw_le"]:
                diff.append(g+" "+val(old))
        return diff
    for num,(n,title) in enumerate(zip(FILES,titles),1):
        rows=now[n]
        put("")
        put("// "+("="*76))
        put(f"// {num:02}   {title}   /   {n}")
        put("// "+("="*76))
        if n in PROFILES:
            for i,r in enumerate(rows):
                if not i or i%25==0 or r["section"]!=rows[i-1]["section"]:
                    put("")
                    put(f'// Section {r["section"]}   /   records {i+1}–{min(i+25,len(rows))}')
                tier=r["name_status"]
                label=r.get("ui_alias",r["name"]) if tier in ("verified","high") else None
                key=(label+"@"+str(r["scope"])) if label else "Unknown_"+r["key"]
                lead=(r["key"]+"   " if label else "")+"["+tier+"]"
                if r["evidence"].startswith("inferred_device_pair"):
                    lead+="   inferred device pair"
                if r["evidence"].startswith("inferred_loading_state"):
                    lead+="   inferred from loading screen UI state"
                if tier=="candidate":
                    lead+=" "+r["name"]
                if "ui_alias" in r and not label:
                    lead+="   UI alias "+r["ui_alias"]
                if "ui_alias" in r and label:
                    lead+="   "+r["name"]
                put(f'{key} = {val(r)}   // {lead}')
                notes=[r["kind"],f'A={r["A"]}',f'B={r["B"]}']
                if default_text(r):
                    notes.append("default? "+default_text(r))
                if "text_constraint_peers" in r:
                    notes.append("A peer "+compact(" / ".join(r["text_constraint_peers"])))
                if r["kind"]=="word32":
                    notes.append(f'0x{r["value"]:08X}')
                st=r["structural"]
                if "decimal_suffix_series" in st:
                    s=st["decimal_suffix_series"]
                    notes.append(f'series {s["stem"]} [{s["index"]}]')
                if "historical_dlog" in st:
                    mask = st["historical_dlog"]
                    groups = [item["group"] for item in mask["flags"]]
                    if mask["unknown_mask"]:
                        groups.append(f'unknown bits 0x{mask["unknown_mask"]:X}')
                    notes.append("DLog groups? (historical SAT) " + (", ".join(groups) or "none"))
                if "possible_utc" in st:
                    notes.append("UTC? "+st["possible_utc"])
                if not label and "suffix_relations" in st:
                    for peer in st["suffix_relations"]:
                        notes.append("stem "+peer["stem"]+" + "+(peer["suffix"] or "(base)"))
                put("//   "+"   ".join(notes+history(r)))
                lines.extend(menu_paths.comments(r))
                for option in r.get("profile_options", []):
                    put("//   " + describe(option))
                for old in r.get("historical_menu",[]):
                    if old["key"].lower()!=r["name"].lower() or old["choices"]:
                        words="   /   "+", ".join(old["choices"]) if old["choices"] else ""
                        put("//   Legacy menu   "+old["key"]+words+"   ("+", ".join(old["sources"])+")")
                if "nibbles" in st:
                    put("//   First eight bytes, low nibble first   "+", ".join(map(str,st["nibbles"])))
                    put("//   Remaining eight bytes   "+st["trailing_bytes"])
                if r.get("observed_family") and len(r["observed_family"])>1:
                    put("//   Seen for this A   "+", ".join(json.dumps(w) for w in r["observed_family"]))
        elif n in TEXTS:
            last=None
            for r in rows:
                if r["group"]!=last:
                    put("")
                    put("// "+r["group"]+"   [verified names]")
                    last=r["group"]
                if r["note"]:
                    put("// "+r["note"])
                lines.extend(menu_paths.comments(r))
                detail=[r["text_type"]]
                if r["hint"]:
                    detail.append(r["hint"])
                if default_text(r):
                    detail.append("default? "+default_text(r))
                put(r["key"]+" = "+val(r)+"   // "+"   ".join(detail+history(r)))
        else:
            db=next(d for d in audit["containers"] if d["set"]==group and d["file"]==n)
            if n.endswith(".kb"):
                put('// Header only. No binding table follows.')
                for r in rows:
                    put(r["key"]+" = "+str(r["value"])+("   // codk" if r["key"]=="bytes.0" else ""))
                continue
            for r in rows[:5]:
                put(r["key"]+" = "+str(r["value"])+"   // "+r["label"])
            put("// Archive ID   "+db["archive_id"])
            if "color_fields" in db:
                put("")
                put("// Candidate COD26 layout   /   offsets in bytes, little endian")
                for c in db["color_fields"]:
                    ty="u"+str(c["width"]*8)
                    v=c["value"]
                    extra=""
                    if "bit0" in c:
                        ty="bit 0"
                        v=str(c["bit0"]).lower()
                    if "profile_key" in c:
                        extra="   "+("matches " if c["equal"] else "differs from ")+c["profile_key"]
                    put(f'Palette.{c["field"]} = {v}   // [candidate] {ty} +{c["offset"]}'+extra)
                put("")
                put("// All color bytes after the 22-byte inner prefix")
            elif n.startswith("color"):
                put("// Unrecognized color archive. Showing raw bytes only.")
            else:
                put("// [high] option spellings reproduce tokens. Historical categories use a table lookup.")
                if "lists" in db:
                    for key in ("console_has_been_read","pc_has_been_read"):
                        put(key+" = "+str(db[key]).lower()+"   // [high] tail bit")
                if "quality_flags_candidate" in db:
                    put("// Block boundaries are inferred. Each code is a byte with unverified menu meaning.")
                    q=db["quality_flags_candidate"]
                    for key in ("test","initialized","custom"):
                        put("Quality."+key+" = "+str(q[key]).lower()+"   // [candidate] +"+str(q["offset"]))
                    for c in db["flags_candidate"]:
                        put(c["block"].replace(" ","")+".initialized = "+str(c["initialized"]).lower()+
                            "   // [candidate] +"+str(c["offset"]))
            for r in rows[5:]:
                if r.get("list_index")==1:
                    put("")
                    put("// "+r["list"]+"   [high] 15 slots")
                if r["kind"]=="u64 token" and r["key"].endswith("01.id"):
                    put("")
                    put("// "+r["key"].split(".slot")[0]+"   "+r.get("block_name","")+"   [candidate]")
                detail=""
                if r["kind"]=="u64 token":
                    source="category " if r["evidence"]=="Historical category" else ""
                    detail=("["+r["name_status"]+"] "+source+r["option"] if r.get("option") else
                            "empty" if not int(r["value"],16) else "[unidentified]")
                    if "profile_candidate" in r:
                        link=r["profile_candidate"]
                        detail+="   /   candidate profile "+link["name"]+" "+link["key"]
                    if r.get("bundle_definition", {}).get("profile_option"):
                        link=r["bundle_definition"]
                        detail+="   /   profile option "+link["profile_option"]+" "+link["id"]
                    elif "historical_profile" in r:
                        link=r["historical_profile"]
                        detail+="   /   historical "+link["name"]+" "+link["id"]
                elif r["kind"]=="bytes":
                    detail="raw gap or flags"
                put(r["key"]+" = "+str(r["value"])+("   // "+detail if detail else ""))
    put("")
    put("// End of the twelve COD26 stores")
    return "\n".join(lines)+"\n"


def unresolved(group,tables):
    binary = [r for n in PROFILES for r in tables[group,n]]
    result=["COD26   /   Open identifications","",coverage(binary),
            "The candidate list also includes spelling matches whose meaning still needs confirmation.","",
            "A candidate needs independent support. For unknowns use a historical name that reproduces the ID,",
            "or a documented isolated change and restoration. Keep mode, input and build fixed.",
            "A repeated series needs the group label and one distinguishing change per ambiguous index.",
            "For a database token, capture the named addition or removal plus a separate reorder.",
            "For a code or color, change one item and retain the exact UI values for both states.",""]
    result.extend(["Evidence by type",
        "  bool   independent two-state changes, then confirm one at a time",
        "  i32, u8, f32   two distinct interior values plus printed limits, units and step",
        "  string   complete menu order, disabled entries and one capture per selection",
        "  word32, opaque   one component change and return, tracking bits and low-first nibbles",
        "  series   list label, visible order and isolated swaps at known positions",""])
    for n in PROFILES:
        rows=tables[group,n]
        for status in ("candidate","unidentified"):
            group_rows=[r for r in rows if r["name_status"]==status]
            result.append(f'{n}   /   {status}   /   {len(group_rows)}')
            by=defaultdict(list)
            for r in group_rows:
                by[r["kind"]].append(r["key"]+(" ("+r["name"]+")" if r["name"] else ""))
            for k,v in sorted(by.items()):
                result.append(f"  {k}   ({len(v)})")
                width=2 if status=="candidate" else 6
                for i in range(0,len(v),width):
                    result.append("    "+"   ".join(v[i:i+width]))
            result.append("")
    if ("Oct",EXTRA[0]) in tables:
        past=sorted(set(r["value"] for r in tables["Oct",EXTRA[0]]
                   if r["kind"]=="u64 token" and int(r["value"],16) and not r.get("option")))
        if past:
            result.append("October-only unresolved favorite token(s)   "+", ".join(past))
    for n in EXTRA[:2]:
        v=[r for r in tables[group,n] if r["kind"]=="u64 token" and int(r["value"],16) and not r.get("option")]
        result.append(f"{n}   /   {len(v)} unmatched populated slots")
        result.extend("  "+r["key"]+"   "+r["value"] for r in v)
    result+=["","Still open even on named fields",
             "• Exact UI wording, capitalization and full enum order for this build.",
             "• A generation and constraints without a matching native range. Default matches can collide.",
             "• Physical button order, spare layout bytes, type 0B purpose and the role of most CDB prefix bytes.",
             "• Unlabeled code meanings, color packing, variant precedence and bindings absent from the header."]
    return "\n".join(result)+"\n"


def export(root,out):
    check(not out.exists(),"choose a fresh private output directory")
    group,tables,audit=build(root)
    reference_text=reference(group,tables,audit)
    todo=unresolved(group,tables)
    audit["current"]=group
    audit["rows"]=[r for (g,n),rows in tables.items() for r in rows]
    audit["profile_name_counts"]=Counter(r["name_status"] for n in PROFILES for r in tables[group,n])
    audit["version"]=5
    audit["profile_identifier_matches"]=sum(r["identifier_match"] for n in PROFILES for r in tables[group,n])
    audit["source_identity"]="set + file + section + field_id + scope + tag for profiles. Text uses set + file + key."
    audit["relation_limits"]="Legacy menu choices are historical. text_binary_leads is an evidence table only, including coincidental matches."
    audit["default_search"]="Bounded typed candidates in descriptors.py. Never infer enum order from index alone."
    doc=json.dumps(audit,ensure_ascii=False,indent=1,allow_nan=False)
    out.mkdir(parents=True,mode=0o700)
    for n,v in (("COD26-Reference.txt",reference_text),("COD26-Field-Map.json",doc+"\n"),("COD26-Unresolved.txt",todo)):
        with (out/n).open("x",encoding="utf-8",newline="\n")as f:
            f.write(v)
    return audit


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    try:
        audit=export(args.input,args.output)
        print(len(audit["files"]),"files.",dict(audit["profile_name_counts"]))
    except (ValueError,OSError,struct.error,zipfile.BadZipFile) as exc:
        ap.exit(1,"Stopped: "+str(exc)+"\n")
