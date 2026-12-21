# COD26 Player Config Decoded

A community-maintained, read-only reference for the Call of Duty COD26 player configuration format, including names, field IDs, and the owner's sanitized decoded profile snapshot (2026-12-19).

**Download the full original sanitized research archive:** [player.26.zip](player.26.zip). Its checksum is in [SHA256SUMS](SHA256SUMS). The original 37-file archive is included byte for byte, and its complete directory tree is expanded here for browsing.

## Latest decoding results

[Read the updated profiles](decoded/) · [See the new matches and evidence](PROGRESS.md) · [Browse the unresolved IDs](UNRESOLVED.md)

The December 20 pass adds **100 distinct names** across 103 records. The original ZIP and expanded archive remain unchanged. The updated text views and field maps include the new matches.

## Browse the original snapshot
- [Main profile (g.cod26.1.0.b)](player.26/ACCOUNT/g.cod26.1.0.b)
- [PM profile (g.cod26.pm.1.0.b)](player.26/ACCOUNT/g.cod26.pm.1.0.b)
- [Local main profile](player.26/ACCOUNT/g.cod26.1.0.l.b) and [local PM profile](player.26/ACCOUNT/g.cod26.pm.1.0.l.b)
- [System configuration](player.26/s.1.0.cod26.txt)
- [Full archive documentation](player.26/README.md) and [redaction notes](player.26/REDACTIONS.md)

The COD26 profile files retain their original names but are human-readable research representations, not game-ready binary files.

## Field ID directory

[Field map (CSV)](field-map.csv) · [Field map (JSON)](field-map.json) · [Name index](FIELD-NAMES.md) · [Format and verification](FORMAT.md)

| Store | Records | Hash-matched names | Unresolved names |
|---|---:|---:|---:|
| Main profile | 916 | 762 | 154 |
| PM profile | 34 | 31 | 3 |
| Local main profile | 2 | 1 | 1 |
| Local PM profile | 1 | 1 | 0 |
| **Total** | **953** | **795** | **158** |

The field map is one row per record, including repeated IDs with different suffixes or stores. All 953 record IDs, suffixes and descriptor pairs were cross-checked against an earlier supplied binary snapshot. A name is marked hash-matched only when its lowercase FNV-1a-32 hash matches the observed record ID. This supports the spelling, but it does not establish a setting's runtime behavior. Unmatched candidate names remain explicitly unresolved.

The archive also contains legacy COD25 profile stores and other configuration files. Some are still opaque or only partially decoded. The redaction report documents their inclusion and previous screening. Opaque binaries cannot be exhaustively certified free of unidentified metadata.

## Contributing

Useful contributions include exact candidate spellings and independently reproduced hashes, store/suffix/descriptor context, and reproducible read-only comparisons. Do not submit account identifiers, device identifiers, authentication data, private player files, game executables, or anti-cheat circumvention instructions.

This is independent research, not official Activision documentation. It does not establish the exact meaning of undocumented flags, server-side matchmaking, enforcement status, or whether modifying a live profile is supported. No game modification or re-encoding tool is included. Do not install the archive over a live game profile.
