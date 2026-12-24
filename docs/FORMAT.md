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

For example, `field_id("ViewHorzSensitivity")` returns `3FBBBA5C`. Hash collisions are possible. A match supports a proposed spelling. Its effect requires separate evidence.

## Evidence in the field map

- `store` and `line` locate the assignment within the corresponding expanded archive member.
- `id_hex`, `suffix`, `descriptor_a`, and `descriptor_b` identify the record.
- `name_status` is `hash_matched` or `unresolved`. See [evidence and methods](RESEARCH.md) for the distinction between a matching spelling and its interpretation.
- `earlier_binary_key_and_descriptors_match` records a historical comparison of the 953 archived assignments against the original binary layout. The public verifier can independently check the archive against [the preserved signatures](../data/profile-layout.csv).
- `earlier_binary_type` records the observed payload kind. The public views show placeholders such as `<f32>` in place of values.

The [CSV](../data/field-map.csv) and [JSON](../data/field-map.json) are generated from the same rows. The [archive](../archive/) retains the original comments and their earlier hypotheses. For a local rendering with the archived example values and current names, run `python -B tools/view_archive.py` from the repository root.
