"""Seed-zero XXH64 and conservative default hypotheses. No external libraries."""
from collections import defaultdict
from functools import lru_cache
import struct

MASK = (1 << 64) - 1
P1, P2, P3, P4, P5 = (11400714785074694791, 14029467366897019727,
                       1609587929392839161, 9650029242287828579, 2870177450012600261)


def rot(x, n):
    x &= MASK
    return ((x << n) | (x >> (64-n))) & MASK


def mix(x, word):
    return rot(x + P2 * word, 31) * P1 & MASK


def xxh64(raw):
    """Independent implementation of the public XXH64 specification, seed 0."""
    i, length = 0, len(raw)
    if length >= 32:
        acc = [(P1+P2) & MASK, P2, 0, -P1 & MASK]
        while i+32 <= length:
            acc = [mix(v, w) for v,w in zip(acc, struct.unpack_from("<4Q",raw,i))]
            i += 32
        h = sum(rot(v,n) for v,n in zip(acc,(1,7,12,18))) & MASK
        for v in acc:
            h = ((h ^ mix(0,v))*P1 + P4) & MASK
    else:
        h = P5
    h = (h+length) & MASK
    while i+8 <= length:
        h = (rot(h ^ mix(0,struct.unpack_from("<Q",raw,i)[0]),27)*P1 + P4) & MASK
        i += 8
    if i+4 <= length:
        h = (rot(h ^ (struct.unpack_from("<I",raw,i)[0]*P1),23)*P2 + P3) & MASK
        i += 4
    for c in raw[i:]:
        h = rot(h ^ (c*P5),11)*P1 & MASK
    h = (h ^ (h>>33))*P2 & MASK
    h = (h ^ (h>>29))*P3 & MASK
    return h ^ (h>>32)


def fold(raw):
    x = xxh64(raw)
    return (x ^ x>>16 ^ x>>32 ^ x>>48) & 65535


@lru_cache(None)
def candidates(kind):
    d = defaultdict(dict)
    def add(fmt,v):
        raw = struct.pack("<"+fmt,v)
        d[fold(raw)][raw.hex()] = v
    if kind == "bool":
        for v in (False,True):
            add("?",v)
    elif kind == "u8":
        for i in range(256):
            add("B",i)
    elif kind in ("i32","word32"):
        for i in range(-10 if kind=="i32" else 0,1001):
            add("i" if kind=="i32" else "I",i)
    elif kind == "f32":
        for v in [i/1000 for i in range(1001)] + [i/100 for i in range(101,501)] + list(range(6,401)) + [0.0025,0.0075,4/3]:
            add("f",v)
    elif kind.startswith("opaque"):
        size = int(kind[6:])
        add(f"{size}s",bytes(size))
        for h,choices in d.items():
            for k in choices:
                choices[k] = "0x"+k
    return d


def defaults(r, observed=()):
    """Only propose matches within the declared domain. Preserve collisions."""
    k,b = r["kind"],r["B"]
    if k == "string":
        found = []
        if b==fold(b""):
            found.append(dict(encoding="empty",value="",hex=""))
        for word in sorted(set(observed)|{r["value"]}):
            raw=word.encode("latin1")+b"\0"
            if fold(raw)==b and word:
                found.append(dict(encoding="literal",value=word,hex=raw.hex()))
        for fmt in ("B","I"):
            for i in range(32):
                raw=struct.pack("<"+fmt,i)
                if fold(raw)==b:
                    found.append(dict(encoding="index"+str(8*len(raw)),value=i,hex=raw.hex()))
        return found
    d = dict(candidates(k).get(b,{}))
    if fold(bytes.fromhex(r["raw_le"]))==b and r["raw_le"] not in d:
        d[r["raw_le"]]=r["value"]
    return [dict(encoding=k,value=v,hex=h) for h,v in d.items()]
