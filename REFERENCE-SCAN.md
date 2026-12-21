# Offline reference scan

## What the follow-up found

The November 2025 BO7 options reference uses literal profile names within option tables keyed by hashes. For two legacy menu slots, converting the literal names to snake case reproduces the stored menu ID with the existing seed.

| Menu ID | Exact menu token | Profile identifier |
|---|---|---|
| 6009F0D7C7812032 | gobblegum_vis | gobblegumVis |
| 611D1AB5ED909650 | display_player_healthbars | displayPlayerHealthbars |

[Source evidence](menu-profile-evidence.csv) includes the option-table key, literal engine argument, recomputed 32-bit ID, source line, operations visible in that block, and a simple default expression where present. The 139 rows contain 127 distinct option-table keys, 34 of which occur in the saved menu catalog, and 117 distinct previously named COD26 profile IDs. Rows with no catalog version are source-only option keys. A block can reference more than one profile identifier. Some referenced names are not mapped in the supplied profiles. A default in the Lua interface is not necessarily the default on disk or in the current game build.

The extended Lua scan also resolves two previously unknown COD26 profile IDs:

| ID | Reconstructed profile name |
|---|---|
| 94E9FA29 | appliedhudlayoutindex_wz |
| ACD5F698 | appliedhudthemeindex_wz |

The HUD editor [suffix helper](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/hudeditorutils.dec.lua#L320-L348) explicitly appends mode suffixes, including `_wz`, and [calls its setter with these two stems](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/hudeditorutils.dec.lua#L952-L976). Both reconstructed names hash to adjacent integer records immediately before `ThemeHueShift_wz`. Both IDs occur in the supplied COD25 snapshots as well. This step brought coverage to 836/953. See [current results](PROGRESS.md) for subsequent additions.

## Larger public dictionaries

Atian COD Tools' [hash-index downloader source](https://github.com/ate47/atian-cod-tools/blob/main/src/core/acts/tools/hashes/hash_index.cpp) identifies two substantial reference packages. Its [HashIndex repository](https://github.com/ate47/HashIndex) also provides plain-text CSV dictionaries.

- [BO7 global dictionary](https://github.com/ate47/HashIndex/blob/main/hashes/global/bo7.csv), 46,872,155 bytes at inspection.
- [BO6 global dictionary](https://github.com/ate47/HashIndex/blob/main/hashes/global/bo6.csv), 24,250,588 bytes.
- [BO7 script dictionary](https://github.com/ate47/HashIndex/blob/main/hashes/scr/bo7.csv), 2,036,099 bytes.
- [echo000/cod-name-db package](https://github.com/echo000/cod-name-db/releases/tag/0.0.400), 72,423,450-byte compressed asset.

The two smaller BO4/BO6 Lua dictionaries (11,372 combined lines) were scanned against the then-current 115 outstanding profile IDs and the two BO7 options files. No additional profile name candidate was found. A later scan of expanded sources recovered six more literal names from BO7 UI scripts. See [the evidence index](upstream-field-evidence.csv). The scanner accepts the plain-text CSVs; unpacked binary dictionary formats require a separate reader or conversion to hash/name CSV.

## Candidate scanner

Run from a checkout with Python 3.9 or later:

```sh
python scan_reference_names.py /path/to/HashIndex/hashes/global/bo7.csv --lua-root /path/to/bo7-source/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua > candidates.csv
```

The script reads only local source text and dictionaries. It emits CSV to stdout. Counts and file names go to stderr. It searches unresolved 32-bit profile IDs using the verified FNV-1a-32 algorithm, open or partially resolved menu IDs using existing seeds, and selected hashed Lua references using dictionary IDs. `--masked60` additionally produces explicitly ambiguous low-60-bit matches. Exact dictionary keys do not alone establish the original string or hash family. Every candidate requires independent source and context checks before promotion to a field map. The script does not alter configuration files or the decode directory.
