# player.26 research reference

This archive is a research reference of decoded representations. It is not a live game configuration. Keep it outside the game's active configuration directory.

Personal identifiers were redacted. The owner's setting values remain, except for the machine-specific fields listed in `REDACTIONS.md`. The account directory is named `ACCOUNT`.

## Name hashing

A profile name is accepted only when the lowercase FNV-1a-32 of that name equals the record ID. The hash starts at `0x811C9DC5`. For each ASCII byte of the lowercase name, XOR the byte into the hash and multiply by `0x01000193`, keeping 32 bits.

## Descriptors and revisions

Descriptor B is a default fingerprint. Descriptor A is not derived. `@N` is a definition revision. `TargetRefreshRate@0` and `TargetRefreshRate@1` in COD26 local text keep identical printed A, B, help text, and choice lists, so a revision bump does not always change the printed definition.

## Confidence

- `verified`: the displayed name hashes to the record ID.
- `inferred`: a label that does not hash to the ID. The hex ID is the key. A hash-checked registry name may be shown beside an inferred alias. Proposed names that were not applied to the registry appear only as comments marked `inferred proposed`.
- `unverified`: a bare hex ID with no accepted name.

## Remaining unknowns

Unnamed IDs, descriptor A, most binary ranges and enums, three preset slots (`shader_quality`, `texture_res`, `reflection_probes_quality`), and color labels remain open.

## Contributing

Another researcher can contribute a candidate name by sending the spelling, the hex ID, the lowercase FNV-1a-32 result, and the store, revision, and schema. A native text comment can be contributed as the setting name, revision, and comment text. Do not send account IDs, device identifiers, GUIDs, monitor or GPU names, driver strings, or copies of live configuration directories.
