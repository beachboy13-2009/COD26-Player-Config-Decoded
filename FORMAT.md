# COD26 profile format and verification

The four COD26 profile streams in the original research were parsed offline. Each stream has one or more sections, beginning with a byte of value 1 and ending with a four-byte zero ID. Each record has an eleven-byte header, followed by a payload.

| Header offset | Width | Observed meaning |
|---:|---:|---|
| 0 | 4 | Little-endian field ID |
| 4 | 1 | Suffix printed as @N |
| 5 | 2 | Little-endian descriptor A |
| 7 | 2 | Little-endian descriptor B |
| 9 | 1 | Payload type tag |
| 10 | 1 | Payload byte length |

Observed payload types include booleans, one-byte integers, little-endian 32-bit integers and words, IEEE-754 binary32 floats, NUL-terminated strings, and opaque fixed-length data. Descriptor meaning, exact enum ranges and the semantics of some suffixes are not independently established here. The source archive uses the term “definition revision” for the suffix.

## Reproducing the name check

The following pure function takes a candidate name and returns its 32-bit ID. It does not read or write any configuration file.

```python
def field_id(name: str) -> str:
    h = 0x811C9DC5
    for byte in name.lower().encode("ascii"):
        h = ((h ^ byte) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08X}"
```

For example, `field_id("ViewHorzSensitivity")` returns `3FBBBA5C`. Hash collisions are possible; a match is evidence for a proposed spelling rather than proof of its real-world effect.

## Evidence in the field map

- `store` and `line` locate the assignment within the corresponding expanded archive member.
- `id_hex`, `suffix`, `descriptor_a`, and `descriptor_b` identify the record.
- `name_status` is either `hash_matched` or `unresolved`. Hex-keyed rows can acquire a matching name through an earlier comment or a later candidate check. The original comment stays unchanged. See [decoding progress](PROGRESS.md) for evidence.
- `earlier_binary_key_and_descriptors_match` records a direct cross-check against the supplied earlier binary snapshot. All 953 records match.
- `earlier_binary_type` records the payload type in that snapshot.
- `source_comment` preserves the commentary in the sanitized archive. This may include unverified proposals, not established names.

The index does not export any historical binary values. For the sanitized snapshot's readable values, refer directly to the expanded archive. The full original sanitized ZIP is distributable as a read-only reference.
