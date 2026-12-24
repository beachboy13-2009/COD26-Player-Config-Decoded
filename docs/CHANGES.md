# December 23, 2026 · Editor and reference update

[Current coverage](../data/README.md) · [Editor guide](../reencode/README.md) · [Previous public tree](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/tree/ce8f0f54d477b4d50b88572ae78a406514ecbbba)

The update adds Windows live mode, copied-ZIP editing, named backups, account selection, import previews, filtered sharing, review, verification and rollback. It also adds the full reader and separates the frozen sample from the current reference.

| Measure | Previous public version | This update |
|---|---:|---:|
| COD26 records with matching names | 875 | 900 |
| Unresolved COD26 records | 78 | 53 |
| Distinct unresolved IDs | 77 | 52 |
| COD25 matches across eight streams | 1,806 | 1,884 |
| Directly editable assignments | 452 | 507 |
| Copy-only assignments | 164 | 139 |
| Read-only assignments under standard rules | 575 | 545 |

The 25 additional COD26 spellings include slide and dive hold-time options, active roll, wingsuit and gas mask variants, loading screen controls and previously unnamed flags. For example, `9222ED32` matches `hasEnrolledInAimAssistExperiment` in a historical accessor. The name alone establishes neither current enrollment nor any effect on matchmaking. Evidence keys are in [names.tsv](../decoder/names.tsv). The parallel [source directory](../decoder/sources.json) links to the references.

## Migrating links and scripts

| Previous location | Current location |
|---|---|
| `player.26.zip`, `SHA256SUMS`, `player.26/` | [archive/](../archive/) |
| Root CSVs, `field-map.json`, name and unresolved lists | [data/](../data/) |
| Root Python scripts | [tools/](../tools/) |
| `FORMAT.md`, `MENU-FORMAT.md` | [docs/](./) |
| `REENCODING.md` | [Editor guide](../reencode/README.md) |
| Progress notes, machine handoff and source scans | [Research and history](RESEARCH.md) |
| `decoded/*.b.txt` | Same paths, with type placeholders. Use [view_archive.py](../tools/view_archive.py) for a local sample with values. |

The new field map preserves archive line numbers. Historical `source_comment` text stays with the original archive instead of appearing as current evidence. The access CSV now includes read-only assignments, both descriptors, experimental guidance and menu row IDs. Filter the `mode` column when migrating scripts. Opaque payload types now include their byte length.
