"""Read historic, matched and projected DDL structures without changing the byte ledger."""
from identifiers import profile_id

FAVORITES_ARCHIVE="DAC0A889560E2334"
COLOR25_ARCHIVE="755D2965245AE2DE"
COLOR26_ARCHIVE="0639EFAC198EE42C"
PRESET26_ARCHIVE="F1B38C10E2BB703D"
PRESET25_ARCHIVE="65C7E60DA0D9A77C"


def ddl(data):
    return f"{int.from_bytes(data[19:27],'little'):016X}"


def favorites(data,rows):
    if ddl(data)!=FAVORITES_ARCHIVE or len(data)!=519:
        return {}
    names=["PC.controller","PC.KBM","Console.controller","Console.KBM"]
    for i,r in enumerate(rows[5:65]):
        r["list"]=names[i//15]
        r["list_index"]=i%15+1
    return dict(list_size=15,lists=names,console_has_been_read=bool(data[518]&1),
                pc_has_been_read=bool(data[518]&2),other_tail_bits=data[518]>>2)


def colors(data,profiles):
    archive=ddl(data)
    if {COLOR25_ARCHIVE:117,COLOR26_ARCHIVE:129}.get(archive)!=len(data):
        return {}
    current=archive==COLOR26_ARCHIVE
    # Ordered fields of the matched legacy archive. Only the twelve indexes widen.
    fields=("Squad3.advancedColor Squad1.index Squad2.index Party.advancedColor Squad3.index Squad4.index "
            "Ally.index Squad5.index Squad6.index Squad2.advancedColor Palette Neutral.advancedColor Squad1.advancedColor "
            "Party.index You.advancedColor Contested.advancedColor Ally.advancedColor Neutral.index Enemy.index Squad6.advancedColor "
            "Squad5.advancedColor Enemy.advancedColor Squad4.advancedColor You.index Contested.index Initialized "
            "Caster.Secondary.advancedColor Caster.Primary.advancedColor Caster.Palette Caster.Secondary.index "
            "Caster.Substitute.advancedColor Caster.Substitute.index Caster.Primary.index Caster.Initialized")
    pos=38
    decoded=[]
    main={r["key"]:r for r in profiles}
    for field in fields.split():
        width=4 if field.endswith(".advancedColor") else 2 if current and field.endswith(".index") and not field.startswith("Caster.") else 1
        raw=data[pos:pos+width]
        item=dict(field=field,offset=pos,width=width,raw_le=raw.hex(),value=int.from_bytes(raw,"little"))
        if field.endswith("Initialized"):
            item.update(bit0=bool(raw[0]&1),other_bits=raw[0]>>1)
        if not field.startswith("Caster.") and "." in field:
            name,sub=field.split(".")
            key=profile_id("colorCustomization"+name+("Index" if sub=="index" else "AdvancedColor"))+"@0"
            if key in main:
                item.update(profile_key=key,equal=main[key]["value"]==item["value"])
        decoded.append(item)
        pos+=width
    if pos!=len(data):
        raise ValueError("palette projection did not consume the file")
    return dict(color_fields=decoded,layout_evidence="12 wider index fields projected" if current else "archive and size match",
                palette_candidates=[r for r in decoded if not r["field"].startswith("Caster.") and r["field"].endswith(".index")])


def presets(data,rows):
    title=ddl(data)
    if {PRESET26_ARCHIVE:1020,PRESET25_ARCHIVE:1543}.get(title)!=len(data):
        return {}
    # Reserve/gap regions are explicit. Nonzero rows justify membership.
    blocks=(["Subtitles","Telemetry","Updates","Quality","Callouts A","Callouts B"]
            if title==PRESET26_ARCHIVE else
            ["Subtitles","Telemetry","Updates","HUD A","HUD B","Quality","Callouts A","Callouts B"])
    for r in rows:
        if r["key"].startswith("block."):
            r["block_name"]=blocks[int(r["key"].split(".")[1])-1]
    quality_pos=837 if title==PRESET26_ARCHIVE else 1360
    v=data[quality_pos]
    # 25 has a telemetry flag after 15 slots. The next 91 bytes are left uninterpreted.
    positions=([92,928,1019] if title==PRESET26_ARCHIVE else [83,219,401,753,1451,1542])
    labels=(["Subtitles","Callouts A","Callouts B"] if title==PRESET26_ARCHIVE else
            ["Subtitles","Telemetry","Updates","HUD A","Callouts A","Callouts B"])
    flags=[dict(block=b,offset=i,raw=data[i],initialized=bool(data[i]&1),other_bits=data[i]>>1)
           for i,b in zip(positions,labels)]
    return dict(block_labels=blocks,flags_candidate=flags,quality_flags_candidate=dict(offset=quality_pos,raw=v,
                test=bool(v&1),initialized=bool(v&2),custom=bool(v&4),other_bits=v>>3))
