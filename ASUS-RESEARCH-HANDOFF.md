# Cursor Asus handoff: large offline COD profile name-dictionary scan

Run on Asus in the heavy configuration for large local processing jobs. Continue the public research in beachboy13-2009/COD26-Player-Config-Decoded. Work from a local checkout of the latest main; keep the original player.26 directory and ZIP byte-for-byte unchanged. Do not modify live game files, run downloaded binaries, inject into the game, or interpret the settings as gameplay recommendations. The objective is decoding, exact names and format evidence.

## Baseline

- 836 of 953 COD26 records have matched names; 113 distinct IDs (117 records) remain open.
- Candidate-only scanner: scan_reference_names.py.
- Target IDs and contextual order: field-map.csv, UNRESOLVED.md.
- Independent sources: UPSTREAM-REFERENCES.md, upstream-field-evidence.csv, menu-profile-evidence.csv, MENU-FORMAT.md.
- The smaller BO4/BO6 Lua dictionaries have already been scanned. Do not spend time repeating them unless required for validation.

## Work

1. Acquire the public text repositories locally in a scratch directory. Record exact commit IDs and SHA256 of the downloaded input files. Use ate47/HashIndex (global/bo7.csv, global/bo6.csv, scr/bo7.csv first), ate47/bo7-source (November 2025 Lua data and October 2026 assets), ate47/atian-cod-tools (algorithm documentation), and echo000/cod-name-db (CSV text where relevant). Direct public source links are in REFERENCE-SCAN.md. No need to download compiled EXEs or run them. For large repos or binary name dictionaries, prefer selected files and documented offline conversion; do not treat a game player CDB as a hash-index CDB.
2. Run the existing scanner on the BO7 global and script dictionaries and the BO6 global dictionary; use the optionsdata.dec.lua and optionsutils.dec.lua files as Lua roots. Save stdout as candidate CSV and stderr as a scan inventory. Then expand the Lua search to the complete settings-related source tree, including the beta and earlier UI snapshots. Add the public name databases only if the initial scan is insufficient. Stream or parallelize local processing as necessary.
3. For each dictionary name candidate, independently recompute lowercase FNV-1a-32 and verify file ordering, payload type, device/mode families, suffix and descriptor records. Exact source literals take precedence. A matching 32-bit hash alone is not conclusive; reject coincidental matches, keep competing candidates and report evidence. For 64-bit menu IDs, compare exact keys and explicitly separate low-60-bit matches, validate full names against documented hash families and existing seeds. Use the stored source hash only as a lookup clue, not proof of original spelling.
4. Investigate whether recovered Lua option names or string-table keys reveal the full namespaces behind the menu, updates and callouts seeds. Reverse the FNV recurrence from known token suffixes, check proposed textual prefixes against multiple independent entries, and report the algorithm and starting basis. Compare menu table keys with literal profile names and source default/enum definitions, recording the exact source reference and build. Do not infer runtime behavior or enum values absent from the source.
5. Only after candidate validation, prepare a proposed patch or a CSV of accepted ID/name pairs and evidence. Do not overwrite the original archive or publish private profile data, game assets, executables, or the upstream dictionaries. Leave ambiguous candidates in a separate file. Do not push or create branches; return a local handoff for review.

## Deliverables

- asus-reference-inventory.md: input source URLs, revisions, hashes, scan counts, runtimes, and gaps.
- asus-profile-candidates.csv: candidate ID, exact candidate spelling, source URL/path and line, algorithm and computed ID, device/mode family, type and ordering corroboration, verdict.
- asus-menu-candidates.csv: candidate menu ID, name/namespace, hash algorithm/basis, source evidence, confidence; distinguish full names, suffixes, and 60-bit-only hits.
- asus-reference-handoff.md: summary, accepted vs rejected and unresolved counts, proposed changes to our existing read-only decoder/reference; how to reproduce with a clean checkout.
- Optional: local patch and tests for publication review. Run python verify.py on any proposed repository copy; compare original player.26.zip SHA256 and all original archive members. Baseline checksum is in SHA256SUMS.

Keep task focused on recovering exact names and making the configuration readable. The parent researcher will review the evidence before publishing new mappings.
