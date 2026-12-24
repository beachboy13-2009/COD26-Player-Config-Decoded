# Evidence and research methods

[Unresolved records](../data/UNRESOLVED.md) · [Name dictionary](../decoder/names.tsv) · [Evidence sources](../decoder/sources.json) · [Contributing](../CONTRIBUTING.md)

## Which evidence answers which question?

| Question | Evidence to check |
|---|---|
| Which record is this? | Store, section, ID, suffix, type, descriptors and length. [Profile format](FORMAT.md) |
| Does a spelling match? | Recompute the profile ID, then check the dictionary's schema and evidence. [Lookup code](../decoder/identifiers.py) |
| Where is it in the UI? | [Menu associations](../data/menu-profile-evidence.csv), [historical option registry](../decoder/option_registry.tsv) and [menu links](../decoder/menu_pages.tsv) |
| Can the editor change it? | [Standard rules](../reencode/STANDARD.md) and [experimental rules](../reencode/EXPERIMENTAL.md) |
| Did the change persist? | Compare separate before, staged and post-exit captures by exact signature. Track manual changes separately. |
| Does it affect gameplay? | Repeated controlled measurements in a specified game build, mode and input device |

A record is one stored occurrence. One ID can appear multiple times. For example, `60B73FCE` occurs in main and PM, so the open record count exceeds the open ID count by one. `PingWheelDelayGpad@1` holds an integer while `PingWheelDelayGpad@2` holds a string. Combining them would lose information.

## Reproduce a candidate search

1. Start with the [open list](../data/UNRESOLVED.md). Inspect the surrounding records in the [profile layouts](../decoded/). Keep device, mode and suffix variants separate.
2. Look for literal identifiers in public profile accessors and option bundles. [Source evidence](../data/upstream-field-evidence.csv) retains the source spelling, including capitalization. [sources.json](../decoder/sources.json) maps source keys to specific upstream revisions.
3. For a local dictionary scan, use the command below. The scanner reads CSV or plain text and can inspect local Lua references. Supply your own source files.
4. For a targeted brute-force spelling search, start from observed setting stems, device suffixes such as `Gpad` and `KBM`, or mode suffixes such as `_mp` and `_wz`. Test literal candidates against the outstanding IDs. Check sibling IDs, profile types and independent sources before proposing a match. Preserve ambiguous results separately.
5. In [names.tsv](../decoder/names.tsv), a source key points to historical evidence. Labels such as `paired`, `family` and `lexical` indicate how a spelling was inferred. Collisions remain possible. Menu aliases, identical values and nearby records alone are insufficient to name a field.

```sh
python -B tools/scan_reference_names.py /path/to/HashIndex/hashes/global/bo7.csv --lua-root /path/to/luafile/ui/utils > candidates.csv
```

The menu tokens use a separate [64-bit slot layout](MENU-FORMAT.md). The catalog covers 250 populated favorite and preset entries across COD25 and COD26. Repeated slots count separately. A token identifies an option. The meaning of its preset code still depends on the associated control.

## Corrections worth keeping

- `86F953E6` matches `AimResponseCurveAdjustAccelValue`. The editor can display the more familiar slope-scale alias.
- `1ECE0A6C` matches `VehicleFOVScale`. The distinct `WeaponFOVScale` record is `A3C1877A`.
- `4772421C` has a [historical bitmask interpretation](../decoder/DLOG.md). Its name and the presence of account flags cannot establish server-side use.
- Descriptor B can support a candidate default. The search space and collisions limit that inference. Matching descriptors do not prove a slider range, default, unit or effect.

## Historical notes

The following links pin the December 21 public tree. Counts and paths there describe that checkpoint. The [current generated reference](../data/README.md) takes precedence.

- [Progress and recovered families](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/blob/ce8f0f54d477b4d50b88572ae78a406514ecbbba/PROGRESS.md)
- [BO7 source, COD Settings Changer, Atian tools and Warzone Settings Manager comparison](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/blob/ce8f0f54d477b4d50b88572ae78a406514ecbbba/UPSTREAM-REFERENCES.md)
- [Dictionary scan results](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/blob/ce8f0f54d477b4d50b88572ae78a406514ecbbba/REFERENCE-SCAN.md)
- [Earlier offline editor scope](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/blob/ce8f0f54d477b4d50b88572ae78a406514ecbbba/REENCODING.md)
