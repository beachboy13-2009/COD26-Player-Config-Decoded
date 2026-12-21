# COD26 Player Config Decoded

A community-maintained, read-only reference for the Call of Duty COD26 player configuration format, including names, field IDs, and the owner's sanitized decoded profile snapshot (2026-12-19).

**[Download the full original sanitized research archive](player.26.zip)**. Its checksum is in [SHA256SUMS](SHA256SUMS). The original 37-file archive is included byte for byte, and its complete directory tree is expanded here for browsing.

## Latest decoding results

[Read the updated profiles](decoded/) · [See the new matches and evidence](PROGRESS.md) · [Browse the unresolved IDs](UNRESOLVED.md) · [Offline editor progress](REENCODING.md)

The updated directory covers **875 of 953 COD26 records (91.82%)**. It adds 36 hash-matched names across 39 records since `9751cbb`. The menu directory now contains full tokens for all 250 populated entries across both titles. See [external reference findings](UPSTREAM-REFERENCES.md) and the [source evidence index](upstream-field-evidence.csv). The original ZIP and expanded archive remain unchanged. The updated text views and field maps include the new matches.

### Offline editor research

[Check coverage by setting](editor-coverage.csv) · [Read the test results](REENCODING.md)

The separate offline prototype supports 452 direct edits and 164 additional settings that can be copied from a matching backup. The 616 records include native text and binary settings. The counts measure a different set from the 953 binary records above. Game acceptance and persistence remain untested.

### Read the files

- [Updated main COD26 profile](decoded/g.cod26.1.0.b.txt) · [PM](decoded/g.cod26.pm.1.0.b.txt) · [Local](decoded/g.cod26.1.0.l.b.txt) · [Local PM](decoded/g.cod26.pm.1.0.l.b.txt)
- [Favorites](decoded/favorites.md) · [Presets](decoded/presets.md) · [Menu ID directory](menu-ids.csv) · [Menu format notes](MENU-FORMAT.md)
- [Offline binary reader](read_profile.py) · [Verification script](verify.py)

With Python 3.9 or newer, run these commands from a local checkout. The first command prints the included COD25 profile in readable form. The second reads the COD25 favorites. The third checks the reference files.

```sh
python read_profile.py player.26/ACCOUNT/g.cod25.1.0.b0
python read_profile.py player.26/ACCOUNT/favoritesettings.cod25.2.cdb
python verify.py
```

The reader accepts offline copies of the observed COD25 and COD26 binary profiles and supported favorite and preset stores. Add `--json` for record metadata. It prints to standard output. Keep any unsanitized output private. The COD25 reader also uses [46 additional COD25 names](cod25-additional-names.csv). It can label 1,806 of 2,000 COD25 records across both saved slots, counting repeated fields in each file. The COD26 files inside the archive are already text, so open those directly.

### Reference research tools

- [Menu-to-profile source evidence](menu-profile-evidence.csv) and [reference scan notes](REFERENCE-SCAN.md)
- [Offline dictionary cross-matcher](scan_reference_names.py) and [local research handoff](ASUS-RESEARCH-HANDOFF.md)

## Browse the original snapshot
- [Main profile (g.cod26.1.0.b)](player.26/ACCOUNT/g.cod26.1.0.b)
- [PM profile (g.cod26.pm.1.0.b)](player.26/ACCOUNT/g.cod26.pm.1.0.b)
- [Local main profile](player.26/ACCOUNT/g.cod26.1.0.l.b) and [local PM profile](player.26/ACCOUNT/g.cod26.pm.1.0.l.b)
- [System configuration](player.26/s.1.0.cod26.txt)
- [Full archive documentation](player.26/README.md) and [redaction notes](player.26/REDACTIONS.md)

The COD26 profile files retain their original names but are human-readable research representations, and cannot be installed as game profiles.

## Field ID directory

[Field map (CSV)](field-map.csv) · [Field map (JSON)](field-map.json) · [Name index](FIELD-NAMES.md) · [Format and verification](FORMAT.md)

| Store | Records | Hash-matched names | Unresolved names |
|---|---:|---:|---:|
| Main profile | 916 | 842 | 74 |
| PM profile | 34 | 31 | 3 |
| Local main profile | 2 | 1 | 1 |
| Local PM profile | 1 | 1 | 0 |
| **Total** | **953** | **875** | **78** |

The field map is one row per record, including repeated IDs with different suffixes or stores. All 953 record IDs, suffixes and descriptor pairs were cross-checked against an earlier supplied binary snapshot. A name is marked hash-matched only when its lowercase FNV-1a-32 hash matches the observed record ID. This supports the spelling, but it does not establish a setting's runtime behavior. Unmatched candidate names remain explicitly unresolved.

The archive also contains legacy COD25 profile stores and other configuration files. Some are still opaque or only partially decoded. The redaction report documents their inclusion and previous screening. Opaque binaries cannot be exhaustively certified free of unidentified metadata.

## Contributing

Useful contributions include exact candidate spellings and independently reproduced hashes, store/suffix/descriptor context, and reproducible read-only comparisons. Do not submit account identifiers, device identifiers, authentication data, private player files, game executables, or anti-cheat circumvention instructions.

This is independent research, not official Activision documentation. It does not establish the exact meaning of undocumented flags, server-side matchmaking, enforcement status, or whether modifying a live profile is supported. No game modification or re-encoding tool is included. Do not install the archive over a live game profile.
