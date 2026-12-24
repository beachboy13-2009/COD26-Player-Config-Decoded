"""Structural observations, kept separate from name confidence and current values."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from identifiers import OPTIONS, CATEGORIES, option_name
from evidence import LINKS, splash_profile
from option_registry import BY_TOKEN
import layouts

# Profile ranges under which these families were observed. Offsets never identify them.
SERIES = {}
for stem, count in [(0x0E1388A3,3),(0x8B824781,10),(0x4092BFC2,10),
                    (0x4552204B,10),(0x1BC0F558,16),(0x8793DDF4,16)]:
    for index in range(count):
        h=stem
        for c in str(index).encode("ascii"):
            h=((h^c)*16777619) & 0xffffffff
        SERIES[f"{h:08X}@0"] = (f"{stem:08X}", index, count)


def relatives(rows):
    """Find shared profile stems without assigning a meaning to any unknown stem."""
    ids={int(r["key"][:8],16) for r in rows if "section" in r}
    groups=defaultdict(list)
    inv=pow(16777619,-1,2**32)
    for x in sorted(ids):
        for ending in ("gpad","kbm","gamepad","gyro","touch","keyboard","_handheld",
                       "horizontal","vertical","left","right","ads","hip","mp","wz","br",""):
            h=x
            for c in ending.encode()[::-1]:
                h=(h*inv & 0xffffffff)^c
            groups[h].append((x,ending))
    peers=defaultdict(list)
    for h,group in groups.items():
        if len(group)<2:
            continue
        for x,ending in group:
            peers[f"{x:08X}"].append(dict(stem=f"{h:08X}",suffix=ending,
                peers={f"{y:08X}":e for y,e in group if y!=x}))
    return peers


# SAT_S6_Last assigns bits to tab groups. See DLOG.md for source and limits.
DLOG_TABS = ("Keyboard & Mouse", "Controller / Gamepad Swap", "Graphics",
             "Audio", "Interface / Color Customization", "Account & Network", "Accessibility")


def historical_dlog(row):
    signature = tuple(row.get(k) for k in ("file", "section", "key", "kind", "tag", "length", "A", "B"))
    if signature != ("g.cod26.1.0.b", 1, "4772421C@0", "i32", "0x06", 4, 6165, 19513):
        return None
    mask = row["value"]
    # The historical reader only processes positive values. Do not expand signed sentinels.
    if mask < 0:
        return None
    return dict(source="SAT_S6_Last", confidence="historical candidate",
                flags=[dict(bit=bit, group=group) for bit, group in enumerate(DLOG_TABS)
                       if mask & (1 << bit)],
                unknown_mask=mask & ~((1 << len(DLOG_TABS)) - 1))


def inspect_profile(row,peers):
    result={}
    kind,key=row["kind"],row["key"]
    raw=bytes.fromhex(row["raw_le"])
    if key == "4772421C@0":
        groups = historical_dlog(row)
        if groups is not None:
            result["historical_dlog"] = groups
    if key[:8] in peers:
        result["suffix_relations"]=peers[key[:8]]
    if row["section"]==1 and key in SERIES and kind=="i32" and row["A"]==6165:
        stem,index,count=SERIES[key]
        result["decimal_suffix_series"]=dict(stem=stem,index=index,expected_size=count)
    if kind=="opaque16" and key=="0384536B@1":
        slots=[x for byte in raw[:8] for x in (byte&15,byte>>4)]
        result["nibbles"]=slots
        result["is_permutation"]=sorted(slots)==list(range(16))
        result["trailing_bytes"]=raw[8:].hex()
        result["non_identity"]=[[j,x] for j,x in enumerate(slots) if j!=x]
    if kind in ("word32","opaque8","opaque16"):
        result["u32_le"]=[int.from_bytes(raw[i:i+4],"little") for i in range(0,len(raw),4)]
        result["set_bits_lsb0"]=[i for i in range(len(raw)*8) if raw[i//8] & (1<<(i%8))]
    if key in ("39662B74@0","685978DB@0") and kind in ("i32","word32") and row["value"]>0:
        result["possible_utc"]=datetime.fromtimestamp(row["value"],timezone.utc).isoformat()
    return result


def container(name,rows,profiles):
    data=bytes.fromhex("".join(r["raw_le"] for r in rows))
    if name.endswith(".kb"):
        return dict(magic="codk",version=rows[1]["value"],tail=rows[2]["value"],
                    payload_bytes=len(data)-9,bindings="unknown")
    if not name.endswith(".cdb"):
        return {}
    report=dict(prefix=data[16:19].hex(),schema_candidate=data[19:27].hex(),
                middle=data[27:33].hex(),signature_candidate=data[33:37].hex(),
                last_prefix_byte=data[37],raw_payload_size=len(data)-38)
    report["archive_id"]=layouts.ddl(data)
    if name.startswith("color"):
        report.update(layouts.colors(data,profiles))
        return report
    if name.startswith("favorite"):
        report.update(layouts.favorites(data,rows))
    else:
        report.update(layouts.presets(data,rows))
    tokens=defaultdict(list)
    blocks=defaultdict(Counter)
    for i,r in enumerate(rows):
        if r["kind"]!="u64 token":
            continue
        key=r["key"]
        block=key.split(".slot.")[0] if ".slot." in key else "favorites"
        blocks[block]["slots"]+=1
        if not int(r["value"],16):
            continue
        blocks[block]["populated"]+=1
        token=r["value"][2:]
        entry=option_name(token)
        if token in CATEGORIES and key.endswith(".id"):
            match = splash_profile(token, profiles)
            if match:
                r["profile_candidate"] = match
        if token in BY_TOKEN:
            r["bundle_definition"]=BY_TOKEN[token]
        if token in LINKS:
            r["historical_profile"]=LINKS[token]
        if entry:
            blocks[block]["matched"]+=1
        r["option"]=entry
        r["name_status"]="high" if entry else "unidentified"
        if key.endswith(".id"):
            rows[i+1]["option"]=r["option"]
            rows[i+1]["code_for_token"]=r["value"]
            r["paired_code"]=rows[i+1]["value"]
        tokens[token].append(key)
    report.update(blocks=blocks,token_locations=tokens,distinct=len(tokens),
                  identified=len(tokens.keys() & (OPTIONS.keys() | CATEGORIES.keys())))
    return report
