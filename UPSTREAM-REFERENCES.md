# External reference comparison (December 21, 2026)

Four community projects were reviewed. The scope is offline name recovery and independent format corroboration. No external executable was run, no third-party source was copied into the reader, and no game configuration was modified.

## BO7 source dump

[ate47/bo7-source](https://github.com/ate47/bo7-source), inspected at commit `41dc0230522e3a7c0fab3d9d8b68f923e4287907`. Its November 2025 decompiled Lua utilities include literal profile identifiers and menu hash keys. The October 2026 dump has other assets, but the inspected October tree did not expose the same Lua directory. The earlier build is a reference, not evidence that all behavior is identical in the December 2026 build.

The [source evidence index](upstream-field-evidence.csv) contains references to 133 previously mapped COD26 names used as literal Engine profile arguments, six new COD26 matches, and seven additional legacy matches. Names are independently compared against lowercase FNV-1a-32. The two device-suffixed names are derived from the documented base name and matching adjacent IDs, not literal names in the source.

| ID | New COD26 name | Evidence |
|---|---|---|
| EDE6DC3C | AutoFireAtEnemyVehicles | [literal base name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L89) |
| 341407A6 | AutoFireAtEnemyVehiclesGpad | base + Gpad, matching adjacent device field |
| 54F4A708 | AutoFireAtEnemyVehiclesKBM | base + KBM, matching adjacent device field |
| 879B3623 | AutoFireAtNeutralVehicles | [literal name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L88) |
| 5FC3EC4F | AutoFireAtObjectsBehavior | [literal name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L87) |
| BFEFC2AC | importSettingsNotifRevision | [literal profile argument](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsutils.dec.lua#L7356) |

The source also explicitly references the previously mapped `hasEverSeen_CODAccountOTP` ([source](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L8193-L8213)). This corroborates a settings/UI reference in that build; it provides no evidence of matchmaking or enforcement behavior.

Three legacy menu IDs initially unresolved occur as option-table keys with explicit references to separately identified profile names (below). In the follow-up pass, two of their exact menu tokens were recovered by snake-case normalization of the literal profile names and independent 63-bit seed hashing: `gobblegum_vis` and `display_player_healthbars`. The `soundImmerseEnable` association now has a matching menu token, `speaker_output_immerse`.

| COD25 menu ID | Associated profile name | Source |
|---|---|---|
| 6009F0D7C7812032 | gobblegumVis | [option](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L3682-L3689) |
| 4EA857C305ED8857 | soundImmerseEnable | [option](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L8283-L8295) |
| 611D1AB5ED909650 | displayPlayerHealthbars | [option](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L9235-L9240) |

The comparison included 20 downloaded decompiled utilities from the November 2025 source tree, plus the candidate dictionaries from the editor and Atian Tools. Profile coverage increases from 828 to 834 of 953; legacy coverage from 1,674 to 1,700 of 2,000.

## COD Settings Changer

[bradselph/COD-Settings-Changer](https://github.com/bradselph/COD-Settings-Changer), inspected at commit `30d942caa9b42a43469b92ad0a6ea4de75a94bf6`. Its [binary settings module](https://github.com/bradselph/COD-Settings-Changer/blob/30d942caa9b42a43469b92ad0a6ea4de75a94bf6/csb_binary.py) gives independently reported mappings for older connected-storage files from controlled settings changes. Twelve of its 15 explicitly named IDs agree with existing COD26 labels or plausible corresponding UI labels. Two layout IDs do not occur in our four COD26 streams or the eight legacy profiles. One mapping conflicts: the editor calls `30B3622F` automatic sprint, but our record matches `ArmorPlateApplyGamepad` and the [BO7 menu code](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L2644) explicitly uses that profile identifier. We retain our hash-checked name.

The editor documents an older CSB layout distinct from the eleven-byte record headers in our COD26 profiles. Its DVAR name list did not produce any additional exact 32-bit profile-name matches. Its license is AGPL-3.0; no implementation was incorporated.

## Atian COD Tools

[ate47/atian-cod-tools](https://github.com/ate47/atian-cod-tools), inspected at commit `18fb00a714e7a955e33c32bca00cbb20765da650`. The [hash algorithm reference](https://github.com/ate47/atian-cod-tools/blob/18fb00a714e7a955e33c32bca00cbb20765da650/docs/dev/hash-algorithms.md) independently documents the 32-bit FNV-1a parameters used by our profile IDs and distinguishes several 64-bit hash families. Its common path dictionary produced no new COD26 field names. The tooling can assist future research on asset names and data definitions; the reviewed documentation does not establish the exact profile or favorite/preset layout.

## Warzone Settings Manager

[warzonesaver/Warzone-Settings-Manager](https://github.com/warzonesaver/Warzone-Settings-Manager), inspected at commit `b0865124b59e6ead73a70f068e466cd7fea6cf34`. The public tree contains documentation and a compressed executable, not inspectable parser source. The README describes backup, restore and export; it offers no verified binary field directory. The executable was not downloaded or executed.

## Additional Lua references

Six literal names were checked against UI conditions, emote utilities, COD HQ, phone verification and the scorestreak layer. See the [line references](upstream-field-evidence.csv) for the exact strings. Both emote keys occur in a conditional that selects the profile name before calling the reader.

## October shared settings

The [shared settings asset](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2026-10-17/scriptbundle/sharedsettingslist/hashed/code_post_gfx.json#L44) gives the literal profile reference `zmHealthbarVisible` for `96645C63`. Both revisions remain in the field maps.

## Remaining work

After the [menu and profile updates](PROGRESS.md), 77 COD26 IDs (78 records) remain without matched names. The strongest follow-up source is a version-matched settings/menu definition or more literal identifiers from the BO7 interface scripts. Use source links, full identifiers, and independently reproduced hashes; retain raw IDs when spelling is uncertain.
