# Menu references in the CDB stores

[COD26 favorites](decoded/favorites.md) · [COD26 presets](decoded/presets.md) · [Combined COD25 and COD26 directory](menu-ids.csv)

The profile record ID is a 32-bit value. These two menu stores use 64-bit slots with the top bit clear in this sample. Names can differ between the two systems. For example, the menu token `look_vert_sens` and the profile name `ViewVertSensitivity` belong to different directories.

## What the bytes contain

The observed files start with `lddc`, little-endian version 2, payload length and CRC32 of the payload. The reader checks those fields, the observed family signature and the expected file size. Indices are one-based. Offsets are zero-based, measured from the file start.

- Favorites have 60 eight-byte slots beginning at byte 38. In the COD26 reference, 28 are populated and 32 are zero. Eleven IDs recur across the two populated groups. The published snapshot annotates favorites with preference values obtained separately. A favorite ID by itself does not encode a preference value.
- Presets have blocks of nine-byte entries. The first eight bytes hold the ID. The final byte is the stored code. A zero code can accompany a populated ID. A universal mapping from codes to menu choices has not been established. Blocks and offsets refer to the observed layouts only.

| Version | Preset blocks, expressed as start × slot count |
|---|---|
| COD26 | 38 × 6, 93 × 27, 338 × 30, 612 × 25, 838 × 10, 929 × 10 |
| COD25 | 38 × 5, 84 × 25, 311 × 10, 402 × 39, 754 × 42, 1135 × 25, 1361 × 10, 1452 × 10 |

The COD25 block at byte 84 has a value of 1 in the sixteenth candidate slot. The directory marks that word as unclassified because it may be metadata. The block boundaries around zero-filled areas remain tentative. The reader skips gaps between blocks. Color presets and the keybind header use different layouts and are outside this reader's scope.

## Checking menu names

For each ASCII byte in the lowercase token, XOR it into the running value, multiply by 1099511628211, then retain the low 63 bits. The following starting values reproduce the observed IDs. They describe the dataset and do not establish any original namespace spelling.

| Group | Starting value | Populated COD26 entries | Evidence |
|---|---|---:|---|
| menu | `1C3DF88F34CD8249` | 74 | 28 favorites, six subtitle, 16 telemetry and 24 graphics entries |
| updates | `357A8AA178720C50` | 8 | Shared starting value followed by the listed suffix |
| callouts | `6C7D5583EF583E9F` | 9 | Shared starting value followed by the listed suffix |

The menu starting value was derived from a known name and checked across other tokens. The updates and callouts groups each require a separate starting value. These two sets are partial spellings. Both were checked against the matching COD25 entries as well. The two slots previously described as `down_callout` resolve separately as `downs_mp` and `downs_wz`.

The `shader_quality`, `texture_res` and `reflection_probes_quality` names all match IDs in the quality block. Their COD26 code bytes are 3, 1 and 2 respectively. A name match does not prove what a particular code means in the UI.

The December 21 follow-up recovered two additional COD25 menu tokens, `gobblegum_vis` and `display_player_healthbars`, using the same menu seed. Both have explicit profile associations in the earlier BO7 Lua reference. The [menu-to-profile evidence index](menu-profile-evidence.csv) records source references separately from hash-derived names. It does not interpret stored preset codes as UI option indices.

The public COD26 archive contains text views. Newly listed numeric IDs are limited to name or suffix matches. Anyone can recompute the IDs from these labels. The separate comparison to the original COD26 binary files requires those files. The COD25 binaries are included in the public archive and can be checked directly.
