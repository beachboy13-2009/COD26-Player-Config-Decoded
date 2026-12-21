# Offline settings editor research

This page tracks a separate prototype that works on copies of original binary profiles and native text files. The public repository remains a read-only reference. Its decoded COD26 files contain readable text, even when the filenames end in .b. They cannot serve as binary inputs.

## December 21, 2026 · 616 supported records

[Search the coverage table](editor-coverage.csv) for a setting by name, key or file. There are **452 directly editable records** and **164 more that support copying from a matching backup**. The 616 records use 574 distinct names, ignoring capitalization. A name can recur in multiple stores or under different suffixes.

| Mode | Records | What the offline prototype accepts |
|---|---:|---|
| Direct | 452 | A typed value checked against the listed kind of evidence |
| Copy only | 164 | A value already present under the same signature in a second COD26 copy |

The copy-only group comprises 81 strings, 49 signed integers and 34 floats. It includes horizontal and vertical gyro sensitivity, the aim response curve type, mouse wheel delay and several camera controls. No numeric bounds or internal strings were guessed from UI label order.

Two archived snapshots had **19 differences** among the 164 copy-only settings. Each was tested separately, then all 19 were transferred together. The other ten files stayed unchanged. The independent reader validated the output. A separate test combined a transfer with a manual Boolean edit and then reversed both, reproducing all 12 input files byte for byte. Generated fixtures exercised all 164 signatures. A generated value tests file handling only.

### Reading the coverage table

- **Mode** distinguishes direct edits from copy-only transfers. Search for the exact store, section and key together. Section zero denotes native text.
- **Name source** identifies the [public map](field-map.csv), a native text assignment or the [October registry](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2026-10-17/scriptbundle/hash_58d62b561648bc74/hashed/code_post_gfx.json). Thirteen binary labels come from October declarations for IDs still unnamed in the published map. Each spelling reproduces the field ID. The example bundle is a public UI lookup key. No profile values are included.
- **Basis** describes the evidence for editing. The original four categories appear below. The expansion adds registry_bool for a two-choice Boolean and donor for a matching backup only. A domain proposed from a peer or chosen for offline tests still needs independent menu confirmation.

## December 21, 2026 · 452 directly editable settings

The prototype now supports **452 independently selectable records across eight stores**, up from 166. Every record passed an isolated offline edit. All 452 also passed a combined edit, independent readback and reverse transfer using generated alternatives. No live acceptance test has been performed.

| Added records | Evidence | Examples |
|---:|---|---|
| 100 native text settings | A printed range, exact list of choices or native Boolean | Frame limits, map cursor speed, vehicle mouse steering sensitivity, motion blur |
| 186 binary switches | A Boolean payload and a matching two-choice declaration in the [October settings registry](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2026-10-17/scriptbundle/hash_58d62b561648bc74/hashed/code_post_gfx.json) | Custom zoom sensitivity switches, gyro sensitivity scaling, subtitles by mode, sprint after slide |

The new switch checks require the matching file, section, ID, suffix, payload type, both descriptors and source declaration. Mixed types and conflicting choice lists were excluded from expansion. A Boolean field does not establish which UI label corresponds to each byte or whether another setting overrides it.

| Store | Directly editable records |
|---|---:|
| Main binary | 248 |
| PM binary | 9 |
| Two local binaries | 2 |
| System text | 124 |
| Three profile text files | 69 |
| **Total** | **452** |

## December 21, 2026 · Selective recovery

The first 166 supported settings are **record signatures**. A setting repeated in main and PM counts twice because each copy can be selected independently. A recognized field name by itself does not qualify a setting for editing.

| Domain evidence | Records |
|---|---:|
| Native text declaration | 93 |
| Boolean payload type | 23 |
| Range or option list from a related text setting | 37 |
| Trial limits for offline checks | 13 |

Two archived snapshots differed on nine supported settings. The prototype transferred those nine in each direction and preserved nine unrelated differences in the destination. The independent reader checked both outputs. A one-setting test changed a single byte within a four-byte camera field. All other files stayed identical. An inverse transfer restored all 12 files byte for byte.

A separate test generated alternate values for the 166 controls, then recovered them through the same selection process. This checks serialization. It cannot establish which values a particular build will accept or retain. There is no live installer in this repository.

## How to contribute

For a control with independently reproducible evidence, share the public UI source revision and line, the store, section, key, suffix, type and descriptors. For a menu observation, specify the build, menu path, input mode, units, available choices and whether one change moved other settings. Leave out personal values, complete saves, account identifiers and machine details.
