# Menu references in the CDB stores

[COD26 favorites](../decoded/favorites.md) · [COD26 presets](../decoded/presets.md) · [Combined COD25 and COD26 directory](../data/menu-ids.csv)

The profile record ID is a 32-bit value. These two menu stores use 64-bit slots with the top bit clear in this sample. Names can differ between the two systems. For example, the menu token `look_vert_sens` and the profile name `ViewVertSensitivity` belong to different directories.

## What the bytes contain

The observed files start with `lddc`, little-endian version 2, payload length and CRC32 of the payload. The reader checks those fields, the observed family signature and the expected file size. Indices are one-based. Offsets are zero-based, measured from the file start.

- Favorites have 60 eight-byte slots beginning at byte 38. In the COD26 reference, 28 are populated and 32 are zero. Eleven IDs recur across the two populated groups. The published snapshot annotates favorites with preference values obtained separately. A favorite ID by itself does not encode a preference value.
- Presets have blocks of nine-byte entries. The first eight bytes hold the ID. The final byte is the stored code. A zero code can accompany a populated ID. A universal mapping from codes to menu choices has not been established. Blocks and offsets refer to the observed layouts only.

| Version | Preset blocks, expressed as start × slot count |
|---|---|
| COD26 | 38 × 6, 93 × 27, 338 × 30, 612 × 25, 838 × 10, 929 × 10 |
| COD25 | 38 × 5, 84 × 15, 311 × 10, 402 × 39, 754 × 42, 1135 × 25, 1361 × 10, 1452 × 10 |

In COD25, 15 telemetry rows occupy bytes 84 through 218. Byte 219 is consistent with an initialization flag after the array, followed by 91 unassigned bytes before the next populated block. The reader skips this interval. The historical layout is supporting evidence and has a different archive ID. Other block boundaries around zero-filled areas remain tentative. Color presets and the keybind header use different layouts.

## Checking menu names

Start with `1C3DF88F34CD8249`. For each ASCII byte in the lowercase token, XOR it into the running value, multiply by 1099511628211 and retain the low 63 bits. All populated menu rows in both titles now use this starting value. Its original namespace spelling is unknown.

| Prefix processed from the common starting value | Intermediate value | COD26 preset names | COD25 preset names |
|---|---|---:|---:|
| `splashes_update_category_` | `357A8AA178720C50` | 8 | 8 |
| `splashes_callout_category_` | `6C7D5583EF583E9F` | 9 | 10 |

Include the trailing underscore. The two downs tokens end with `downs_mp` and `downs_wz`. The older set also includes `splashes_callout_category_body_shield`. For compatibility the reader still accepts the original updates and callouts suffix arguments.

The `shader_quality`, `texture_res` and `reflection_probes_quality` names all match IDs in the quality block. Their COD26 code bytes are 3, 1 and 2 respectively. A name match does not prove what a particular code means in the UI.

The public COD26 archive contains text views. Newly listed numeric IDs are limited to full name matches. Anyone can recompute the IDs from these labels. The separate comparison to the original COD26 binary files requires those files. The COD25 binaries are included in the public archive and can be checked directly.
