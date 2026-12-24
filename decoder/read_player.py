"""Render all twelve supplied COD26 stores as plain text. Python 3.9+, offline."""
from pathlib import Path, PurePosixPath
from collections import defaultdict
import argparse, json, re, struct, zipfile
from decode import read, check, cohort, show

MAIN = "g.cod26.1.0.b"
PM = "g.cod26.pm.1.0.b"
PROFILES = (MAIN, PM, "g.cod26.1.0.l.b", "g.cod26.pm.1.0.l.b")
TEXTS = ("g.cod26.1.0.l.txt", "g.cod26.1.0.txt", "g.cod26.pm.1.0.l.txt", "s.1.0.cod26.txt")
EXTRA = ("favoritesettings.cod26.2.cdb", "settingspresets.cod26.2.cdb",
         "colorpreset.cod26.2.cdb", "keybinds.cod26.kb")
FILES = PROFILES + TEXTS + EXTRA
REGEX = re.compile(r"(.+@\d+);(\d+);(\d+) = (.*)")
TYPES = {"bool":"switch","i32":"integer","u8":"byte","word32":"32-bit word",
         "f32":"float","string":"choice","opaque8":"8 bytes","opaque16":"16 bytes"}



# Schema notes apply to the reference layout only.
CLUES = {
    (MAIN, "BBB0F415@1"): "Check the sequence against local text zoom levels before assigning axes.",
    (MAIN, "10BE4C86@0"): "Tag 0B is opaque. Use the length byte to locate the next record.",
    (MAIN, "685978DB@0"): "Possible timestamp. A shared descriptor alone does not establish a color.",
    (MAIN, "0384536B@1"): "Compare with the layout switch at 2ADC37B0@1. Button order is unconfirmed.",
    (MAIN, "123E1F55@1"): "Integer delay. Scope 2 holds a separate string.",
    (MAIN, "68573C1D@1"): "Integer delay. Scope 2 holds a separate string.",
}


def collect(root):
    """Pick only the exact player filenames. Never extract archive members to disk."""
    sets = defaultdict(dict)
    def ingest(key, size, load):
        name = PurePosixPath(key).name
        if name not in FILES:
            return
        group = cohort(key)
        check(name not in sets[group], "multiple copies of "+name+" in "+group)
        check(0 < size <= 1048576, "unexpected file size in "+name)
        sets[group][name] = load()
    if root.is_dir():
        for f in sorted(root.rglob("*")):
            if f.is_file() and not f.is_symlink() and f.name in FILES:
                ingest(f.relative_to(root).as_posix(), f.stat().st_size, f.read_bytes)
    else:
        with zipfile.ZipFile(root) as z:
            for f in z.infolist():
                if not f.is_dir():
                    ingest(f.filename.replace(chr(92),"/"), f.file_size, lambda: z.read(f))
    check(sets, "no supported COD26 stores found")
    return dict(sets)


def parse(name, data, group):
    if name not in TEXTS and not re.fullmatch(r"(?:g\.cod25(?:\.pm)?\.1\.0(?:\.l)?|s\.1\.0\.cod25)\.txt[01]",name):
        records, sections = read(name, data, group)
        indexed={r["key"]:r for r in records}
        if len(indexed)!=len(records):
            indexed={f'{r["section"]}/{r["key"]}/{r["tag"]}':r for r in records}
        return indexed, sections
    lines = data.decode("utf-8-sig").splitlines()
    check(lines and lines[0].strip()=="1" and "\0" not in "".join(lines), "unexpected text format in "+name)
    records = {}
    category, pending = "General", ""
    for number, line in enumerate(lines[1:],2):
        if not line.strip():
            continue
        if line.startswith("//"):
            if lines[number-2].strip()=="//":
                category = line[2:].strip()
                pending = ""
            else:
                pending = line[2:].strip()
            continue
        match = REGEX.fullmatch(line)
        check(match is not None, f"unparsed line {number} in {name}")
        key, a, b, raw = match.groups()
        check(key not in records, "duplicate text field "+key)
        value, _, hint = raw.partition(" // ")
        records[key] = dict(key=key, A=int(a), B=int(b), value=value, raw_le=value.encode().hex(),
                            kind="text", group=category, note=pending, hint=hint, line=number)
        pending = ""
    check(records, "no assignments in "+name)
    return records, 0


def snapshot(files, group):
    return {name:parse(name,files[name],group) for name in FILES if name in files}


def val(r):
    if r["kind"]=="text":
        return r["value"] or '""'
    if r["kind"]=="f32":
        # Find a readable short decimal that packs back into the same float.
        for digits in range(1,10):
            text=format(r["value"],f".{digits}g")
            try:
                if struct.pack("<f",float(text)).hex()==r["raw_le"]:
                    if "e" in text and 1<=abs(float(text))<1e7 and float(text).is_integer():
                        return str(int(float(text)))
                    return text
            except OverflowError:
                pass
    if r["kind"].startswith("opaque"):
        return "0x"+r["raw_le"]
    return show(r)


def metadata(r):
    return tuple(r.get(k) for k in ("section","kind","A","B","tag"))


def movement(before, after):
    return [k for k,t in after.items() if k in before and metadata(t)==metadata(before[k])
            and t["raw_le"]!=before[k]["raw_le"]]


def description(r):
    evidence, label = r["evidence"],r["label"]
    # Surface only literal information from tokens. Fields are still keyed by store.
    if r["kind"]=="string" and label=="Stored choice":
        return "Choice [token]"
    if evidence=="Unassigned" and (label=="Unassigned field" or label.startswith("Unassigned float") or label=="Opaque bytes"):
        return TYPES[r["kind"]].capitalize()+" [?]"
    return label+" ["+{"Token":"token","Unassigned":"?","Candidate":"hint","Confirmed pair":"pair",
                        "Identifier":"name match","Mapped":"mapped","Matched":"match"}[evidence]+"]"


def anchors(rows):
    """File-order bookmarks. A nearby word does not label other entries."""
    pivot = {i:description(r).split(" [")[0] if r["evidence"] in ("Mapped","Matched","Confirmed pair")
             else val(r) for i,r in enumerate(rows) if (r["kind"]=="string" and len(r["value"])>3
              or r["evidence"] in ("Mapped","Matched","Confirmed pair"))}
    for i in range(0,len(rows),24):
        words=list(dict.fromkeys(pivot[j] for j in range(i,min(len(rows),i+24)) if j in pivot))
        if not words:
            counts={}
            for r in rows[i:i+24]:
                name=TYPES[r["kind"]]
                counts[name]=counts.get(name,0)+1
            words=[f"{v} × {k}" for k,v in counts.items()]
        yield i, "  /  ".join(words[:3])


def historical(table, name, row):
    pieces=[]
    for date, by_file in table.items():
        if name not in by_file:
            continue
        prev=by_file[name][0].get(row["key"])
        if prev is None:
            pieces.append(date+" absent")
        elif prev["kind"]!=row["kind"]:
            pieces.append(date+" type "+prev["kind"])
        else:
            if prev["raw_le"]!=row["raw_le"]:
                pieces.append(date+" "+val(prev))
            for k in ("A","B","section"):
                if prev.get(k)!=row.get(k):
                    pieces.append(date+" "+k+"="+str(prev.get(k)))
    return "  |  "+"  ·  ".join(pieces) if pieces else ""


def render(data, group, history, notes=None):
    notes={} if notes is None else notes
    valid={name+" "+k for name in FILES for k in data[name][0]}
    check(isinstance(notes,dict) and notes.keys() <= valid,"notes must use existing file and key pairs")
    check(all(isinstance(v,str) and v.isprintable() and 0<len(v)<=500 for v in notes.values()),
          "notes must be short single-line strings")
    def personal(name,key):
        if name+" "+key in notes:
            put("       My note    "+notes[name+" "+key])
    lines=[]
    put=lines.append
    pcount=sum(len(data[f][0]) for f in PROFILES)
    tcount=sum(len(data[f][0]) for f in TEXTS)
    put("COD26    /    PLAYER SETTINGS                                      "+group.upper())
    put("Read-only reference    •    Private copy    •    Keep outside the game folder")
    put("")
    put(f"{pcount} binary profile records    /    {tcount} named assignments    /    3 databases    /    1 keybind header")
    put("Find a section by its bracketed number. Each source stays in its original order.")
    put("The same ID can mean different things across files or scopes. No precedence is assumed.")
    put("")
    titles=("Main profile","PM profile","Local profile","PM local profile","Local settings",
            "Account settings","PM local settings","System settings","Favorite slots",
            "Preset slots and codes","Color bytes","Keybind header")
    for n,name in enumerate(FILES,1):
        rows,sec=data[name]
        unit="record" if sec else "assignment" if name in TEXTS else "decoded row"
        put(f"  [{n:02}]  {titles[n-1]:27} {name:34} {len(rows):4} "+unit+("s" if len(rows)!=1 else ""))
    put("")
    put("[name match]  Dictionary name reproduces the ID. See reference.py for confidence and sources.")
    put("[mapped]  Mapping bundled with the original research.")
    put("[match]   Earlier menu values match a field or a group. A group can still have unknown order.")
    put("[pair]    Player identified both camera sliders together. See reference.py for the two historical names.")
    put("[token]   A word saved by the game.   [hint]  A hypothesis.   [?]  Menu name unknown.")
    put("UI names are separate from runtime effects. A saved switch can be inactive in your mode.")
    put("A/B are numeric descriptors. Byte offsets start at zero and point to values.")
    put("Block headings show nearby words for navigation only. Each row stands on its own.")
    put("Indented clues are reference notes. Check their scope against your own file.")
    put("The text sections include local device identifiers. Keep the full export private.")
    if history:
        put("History shows differences only where an older copy exists. Absent means a field was missing.")
        put("Dates refer to the supplied archive. October used a different profile revision.")
    if "Dec12" in history:
        put("")
        put("CHANGES    /    December 12 → packaged live    /    profile and named values")
        put("Only matching keys with the same type and descriptors appear here.")
        for name in PROFILES+TEXTS:
            if name not in history["Dec12"]:
                continue
            then=history["Dec12"][name][0]
            now=data[name][0]
            altered=movement(then,now)
            put("")
            put(f"  {name}    {len(altered)} changed")
            for key in altered:
                r=now[key]
                suffix="    "+description(r) if name in PROFILES else ""
                put(f"    {key}    {val(then[key])} → {val(r)}"+suffix)
    if "Oct" in history and MAIN in history["Oct"]:
        put("")
        put("SWITCHES    /    October → packaged live    /    main profile only")
        put("Use the row numbers below to find nearby choices in [01]. An old value is only a reference.")
        now=data[MAIN][0]
        then=history["Oct"][MAIN][0]
        changes=set(movement(then,now))
        for target in [True,False]:
            keys=[f"{i:03} {k}" for i,(k,r) in enumerate(now.items(),1) if k in changes and r["kind"]=="bool" and r["value"]==target]
            put("")
            put("  "+("Off → on" if target else "On → off")+f"    ({len(keys)})")
            for i in range(0,len(keys),4):
                put("    "+"     ".join(keys[i:i+4]))
    for n,name in enumerate(FILES,1):
        rows,sec=data[name]
        put("")
        put(f"[{n:02}]  {titles[n-1].upper()}    /    {name}")
        put("─"*78)
        if name in PROFILES:
            put(f"{len(rows)} fields in {sec} sections including any empty sections.")
            put("Row    ID@scope     Value and reading    |    type, byte offset, A/B    |    earlier differences")
            seq=list(rows.values())
            bookmarks=dict(anchors(seq))
            for i,r in enumerate(seq):
                if i in bookmarks:
                    put("")
                    put(f"  {i+1:03}–{min(i+24,len(rows)):03}    "+bookmarks[i])
                lead=f"{i+1:03}    {r['key']}    {val(r)}    {description(r)}"
                trail=f"  |  {r['kind']}  +{r['offset']}  {r['A']}/{r['B']}"
                put(lead+trail+historical(history,name,r))
                personal(name,r["key"])
                if r["evidence"]!="Identifier" and (name,r["key"]) in CLUES:
                    put("       Clue    "+CLUES[name,r["key"]])
                if r["kind"]=="opaque16":
                    ns=[n for b in bytes.fromhex(r["raw_le"])[:8] for n in (b&15,b>>4)]
                    if sorted(ns)==list(range(16)):
                        swaps=", ".join(f"{j}→{x}" for j,x in enumerate(ns) if x!=j)
                        put("       Low nibble first, slots 0–15. Differences from identity = "+(swaps or "none")+". Buttons unknown.")
                if r["kind"]=="word32" and 0<r["value"]<2**24:
                    put(f"       Same integer in hex = 0x{r['value']:06X}. Channel order unknown.")
                if name==PM and r["key"] in data[MAIN][0]:
                    peer=data[MAIN][0][r["key"]]
                    put(f"       Same key in main = {val(peer)}  ({peer['kind']}, {peer['A']}/{peer['B']})"+
                        ("    Different type or descriptors." if metadata(peer)!=metadata(r) else ""))
        elif name in TEXTS:
            prev=None
            for r in rows.values():
                if prev!=r["group"]:
                    put("")
                    put("  "+r["group"].upper())
                    prev=r["group"]
                put(f"L{r['line']:03}    {r['key']} = {val(r)}  |  {r['A']}/{r['B']}"+historical(history,name,r))
                personal(name,r["key"])
                if r["note"] or r["hint"]:
                    put("        "+"  ·  ".join(v for v in [r["note"],r["hint"]] if v))
        else:
            if name.endswith(".cdb"):
                put("Header and CRC32 checked. See reference.py for archive projections and confidence.")
            else:
                put("No payload follows this header. Active bindings cannot be inferred from it.")
            seen={}
            for key,r in rows.items():
                extra=""
                if r["kind"]=="u64 token" and int(r["value"],16):
                    if r["value"] in seen:
                        extra="    repeats "+seen[r["value"]]
                    seen.setdefault(r["value"],key)
                put(f"+{r['offset']:04}    {key:23} = {val(r)}    {r['label']}"+extra)
                personal(name,key)
    put("")
    put("END    /    12 source files    /    No executable or game settings changed.")
    return "\n".join(lines)+"\n"


def make(root, out, notes=None):
    sets=collect(root)
    group="Live" if "Live" in sets else "Input"
    check(group in sets,"expected the research pack or a copy of one players tree")
    missing=set(FILES)-sets[group].keys()
    check(not missing,"missing "+", ".join(sorted(missing)))
    data=snapshot(sets[group],group)
    history={k:snapshot(sets[k],k) for k in ("Oct","Dec12") if group=="Live" and k in sets}
    contents=render(data,group,history,notes)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(contents)
    return contents


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path,help="research ZIP, extracted pack or one copied players tree")
    parser.add_argument("output",type=Path,help="new private .txt file outside the game")
    parser.add_argument("--notes",type=Path,help="optional private JSON object mapping file and key to note")
    args=parser.parse_args()
    try:
        notes=json.loads(args.notes.read_text(encoding="utf-8-sig")) if args.notes else {}
        make(args.source,args.output,notes)
        print("Wrote all 12 COD26 stores to",args.output)
    except (ValueError, OSError, struct.error, zipfile.BadZipFile) as exc:
        parser.exit(1,str(exc)+"\n")
