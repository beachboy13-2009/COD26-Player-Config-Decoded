# Decoding progress · December 20–21, 2026

The first field map identified 692 records. The current map identifies 875 of 953 records (91.82%), with 77 distinct IDs still open. Each update below was checked against the 32-bit field ID and the record's position, suffix and two descriptors in the supplied binary reference. The [updated text views](decoded/) keep the original values and show the matched name beside its ID.

## December 21 · Offline editor research

[Offline editor progress](REENCODING.md) covers 452 directly editable records on copies, up from 166. Another 164 support matching-backup transfers. [Search all 616 records](editor-coverage.csv). The published reader and the 875 mapped records here remain unchanged.

## December 21 · Profile families and full menu names

Compared with `9751cbb`, the main profile gains **36 spellings across 39 records**. The 77 remaining IDs cover 78 records because `60B73FCE` occurs in both main and PM.

- Six additional literal names from the November 2025 BO7 UI scripts match these records and both older saved slots. The [evidence index](upstream-field-evidence.csv) preserves the source spelling, including the unusual `Gpd` ending in `emoteWheelPositionGpd`.
- The [October shared settings list](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2026-10-17/scriptbundle/sharedsettingslist/hashed/code_post_gfx.json#L44) names `zmHealthbarVisible` directly. Its ID `96645C63` occurs as a Boolean at suffix 0 and an integer at suffix 1 in COD26 and both COD25 main slots. The meaning of the integer remains open.
- The two `AutoFireAtEnemyEquipment` and two `MeatShieldInputType` device variants match the observed order and IDs. The latter pair each has two string revisions. A shared stem means the two endings provide dependent evidence.
- Twenty-five messaging and splash names match the profile IDs. The verifier checks their suffixes, descriptors and types against both archived COD25 main slots. For example, menu token `splashes_callout_category_downs_mp` corresponds to candidate profile name `splashes_callout_downs_setting_mp`. Keep menu codes separate from profile values.
- The [menu prefix check](MENU-FORMAT.md) now accounts for every populated favorite and preset entry. The legacy reader treats byte 219 as probable metadata and skips the following 91 bytes. The catalog contains 156 distinct menu IDs across 250 entries.
- Including 46 legacy-only names, the reader labels 1,806 of 2,000 COD25 records. The paired `WallDiveBehaviorGpad` and `WallDiveBehaviorKBM` spellings fit adjacent records. The former shares ID `51A0DC03` with `Walkkeybindlayoutdefault`, so the preferred reading remains provisional.

## What changed

- The archive already proposed 47 exact spellings in comments. Rechecking them recovers 49 records because two names recur in the PM store.
- Three consecutive lists match `CustomLoadScreensFavoriteItems_` followed by `DMZ`, `MW` or `WZ` and a digit from 0 through 9. All 30 hashes match in file order.
- The sequence near `HasEverSeen_CODAccountOTP` includes four `HasEverPlayed_` fields and two additional `HasEverSeen_` fields. These matches alone reveal nothing about server-side use.
- Seven consecutive notification IDs share the prefix `NotificationAlert`. A related pair matches group invitation and message notifications.
- An [older COD Engine Research profile enumeration](https://codresearch.dev/index.php/Category:Save_Data) corroborates five of the spellings marked as legacy matches below. Their presence in this profile was checked separately.

## Second pass

The first update added 100 distinct names across 103 records. This pass adds another 33 names and 33 records.

- `86F953E6` matches `AimResponseCurveAdjustAccelValue`. It is a float between `AimAssistType` and `AimResponseCurveType`. The archive alias `AimResponseCurveSlopeScale` produces `7882BF47`. The spelling is a strong candidate based on the ID, value type and position. Its runtime meaning remains open.
- All 16 `Sound_hcomp_Curve` IDs match in order immediately before `Sound_hcomp_enabled`.
- The Gpad and KBM pairs for `AutoCrouchTacSprintOnly`, `TacticalADSResetBehavior` and `ToggleUseInteractEnable` match. `MantleAssistTacSprintOnly` has Gamepad, KBM and Touch entries. `MountReturnEnabled` has Gamepad and KBM entries.
- The [menu ID directory](menu-ids.csv) is independent of the 953 profile records. The first pass matched all 28 populated COD26 favorites and 46 preset entries. The remaining 17 preset entries initially had only suffix matches. See the [menu format notes](MENU-FORMAT.md).

## Legacy profiles

Before the external-reference pass, the offline reader labeled 1,674 of 2,000 COD25 records across all eight archived binary profiles, counting both saved slots. This includes 27 [additional names](cod25-additional-names.csv) with IDs absent from the COD26 profile set. The legacy records are separate from the COD26 coverage figure.

## Third pass: external references (December 21)

The BO7 Lua reference supplies four previously unresolved names directly; two more follow from the device-suffix family. Seven additional ID/name pairs occur only in the COD25 snapshots. See [external reference findings](UPSTREAM-REFERENCES.md) for the evidence, version caveats, and comparison against other projects.

At that point the legacy reader labeled 1,700 of 2,000 records, including 34 additional COD25-only names. The [source evidence index](upstream-field-evidence.csv) also links 133 previously mapped COD26 IDs to literal profile arguments in the BO7 Lua scripts.

## Follow-up: dynamic mode names, menu cross-references and large dictionary scan

Two more COD26 profile names match the HUD editor's mode-suffixed fields: `94E9FA29` = `appliedhudlayoutindex_wz` and `ACD5F698` = `appliedhudthemeindex_wz`. The [helper](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/hudeditorutils.dec.lua#L320-L348) appends the mode suffix at runtime. Both fields are also present in the COD25 legacy streams. Coverage is now 836/953 COD26 and 1,704/2,000 COD25.

Two previously unresolved legacy CDB tokens now match the observed IDs: `gobblegum_vis` and `display_player_healthbars`. The [menu source index](menu-profile-evidence.csv) records 139 literal option-to-profile references covering 127 distinct menu keys and 117 known COD26 profile IDs. These are version-specific source associations, not additional COD26 field-name matches.

The [offline candidate scanner](scan_reference_names.py) supports plain-text hash dictionaries and local Lua references. The full BO7/global hash index is a larger local research job; the [handoff](ASUS-RESEARCH-HANDOFF.md) describes the inputs and checks. This release makes no completeness claim for the larger dictionaries.

## How to read the results

The lowercase FNV-1a check is documented in [FORMAT.md](FORMAT.md). It cannot establish capitalization or guarantee uniqueness. Multiple strings can share an ID. The new directory includes candidates supported by an existing proposal, a related set of fields, a legacy name, or the field's position and data type. Ambiguous matches remain open. Original comments in the CSV and JSON are preserved as historical evidence, even when a proposed spelling now passes the hash check.

## Added names

| ID | Spelling | Records | Evidence |
|---|---|---:|---|
| `B2153D95` | `AcceptedEULA` | 1 | matching ID, alphabetical position and storage type |
| `86F953E6` | `AimResponseCurveAdjustAccelValue` | 1 | matching ID, alphabetical position and storage type |
| `B8841649` | `AlwaysBlockClanInvites` | 1 | matching ID, alphabetical position and storage type |
| `09677993` | `AppearOffline` | 1 | archive proposal |
| `BD36F045` | `ArachnophobiaMode` | 1 | archive proposal |
| `F2216204` | `AutoCrouchTacSprintOnlyGpad` | 1 | device-specific family in adjacent records |
| `02403F26` | `AutoCrouchTacSprintOnlyKBM` | 1 | device-specific family in adjacent records |
| `EE379CD8` | `AutoFireEnableSniperGpad` | 1 | archive proposal |
| `39A97E4A` | `AutoFireEnableSniperKBM` | 1 | archive proposal |
| `8E965F90` | `AutoFireTouchWeaponClassBitFlag` | 1 | profile vocabulary and ordering |
| `4740E535` | `AutoMantleAnyDirectionTouch` | 1 | archive proposal |
| `D1BADC9A` | `BRSquadmateOutline` | 1 | archive proposal |
| `12F80C95` | `CrosshairSpreadEnabled` | 1 | archive proposal |
| `BBBFFF69` | `CustomLoadScreens0` | 1 | archive proposal |
| `BABFFDD6` | `CustomLoadScreens1` | 1 | archive proposal |
| `B9BFFC43` | `CustomLoadScreens2` | 1 | archive proposal |
| `4F16DBA3` | `CustomLoadScreensFavoriteItems_DMZ0` | 1 | three ten-slot lists in sequence |
| `4E16DA10` | `CustomLoadScreensFavoriteItems_DMZ1` | 1 | three ten-slot lists in sequence |
| `5116DEC9` | `CustomLoadScreensFavoriteItems_DMZ2` | 1 | three ten-slot lists in sequence |
| `5016DD36` | `CustomLoadScreensFavoriteItems_DMZ3` | 1 | three ten-slot lists in sequence |
| `5316E1EF` | `CustomLoadScreensFavoriteItems_DMZ4` | 1 | three ten-slot lists in sequence |
| `5216E05C` | `CustomLoadScreensFavoriteItems_DMZ5` | 1 | three ten-slot lists in sequence |
| `5516E515` | `CustomLoadScreensFavoriteItems_DMZ6` | 1 | three ten-slot lists in sequence |
| `5416E382` | `CustomLoadScreensFavoriteItems_DMZ7` | 1 | three ten-slot lists in sequence |
| `5716E83B` | `CustomLoadScreensFavoriteItems_DMZ8` | 1 | three ten-slot lists in sequence |
| `5616E6A8` | `CustomLoadScreensFavoriteItems_DMZ9` | 1 | three ten-slot lists in sequence |
| `990429F6` | `CustomLoadScreensFavoriteItems_MW0` | 1 | three ten-slot lists in sequence |
| `9A042B89` | `CustomLoadScreensFavoriteItems_MW1` | 1 | three ten-slot lists in sequence |
| `970426D0` | `CustomLoadScreensFavoriteItems_MW2` | 1 | three ten-slot lists in sequence |
| `98042863` | `CustomLoadScreensFavoriteItems_MW3` | 1 | three ten-slot lists in sequence |
| `9D043042` | `CustomLoadScreensFavoriteItems_MW4` | 1 | three ten-slot lists in sequence |
| `9E0431D5` | `CustomLoadScreensFavoriteItems_MW5` | 1 | three ten-slot lists in sequence |
| `9B042D1C` | `CustomLoadScreensFavoriteItems_MW6` | 1 | three ten-slot lists in sequence |
| `9C042EAF` | `CustomLoadScreensFavoriteItems_MW7` | 1 | three ten-slot lists in sequence |
| `A104368E` | `CustomLoadScreensFavoriteItems_MW8` | 1 | three ten-slot lists in sequence |
| `A2043821` | `CustomLoadScreensFavoriteItems_MW9` | 1 | three ten-slot lists in sequence |
| `9B4921A1` | `CustomLoadScreensFavoriteItems_WZ0` | 1 | three ten-slot lists in sequence |
| `9A49200E` | `CustomLoadScreensFavoriteItems_WZ1` | 1 | three ten-slot lists in sequence |
| `99491E7B` | `CustomLoadScreensFavoriteItems_WZ2` | 1 | three ten-slot lists in sequence |
| `98491CE8` | `CustomLoadScreensFavoriteItems_WZ3` | 1 | three ten-slot lists in sequence |
| `9F4927ED` | `CustomLoadScreensFavoriteItems_WZ4` | 1 | three ten-slot lists in sequence |
| `9E49265A` | `CustomLoadScreensFavoriteItems_WZ5` | 1 | three ten-slot lists in sequence |
| `9D4924C7` | `CustomLoadScreensFavoriteItems_WZ6` | 1 | three ten-slot lists in sequence |
| `9C492334` | `CustomLoadScreensFavoriteItems_WZ7` | 1 | three ten-slot lists in sequence |
| `93491509` | `CustomLoadScreensFavoriteItems_WZ8` | 1 | three ten-slot lists in sequence |
| `92491376` | `CustomLoadScreensFavoriteItems_WZ9` | 1 | three ten-slot lists in sequence |
| `06FB4393` | `DamageNumbersMP` | 1 | archive proposal |
| `AAE113FD` | `DirectionalCompassType` | 2 | related names in the same family |
| `0CE8BC2D` | `DirectionalCompassTypeBR` | 1 | related names in the same family |
| `7ECE64DC` | `EnableKillstreakMinimalMode` | 1 | archive proposal |
| `405ECDA1` | `FirstTimePlayedSPTime` | 1 | legacy setting and binary ID |
| `0A652CF5` | `FixedMovementJoystickTouch` | 1 | archive proposal |
| `FCFEE23F` | `HasEverPlayed_MainMenu` | 1 | legacy setting and binary ID |
| `B9A69DD1` | `HasEverPlayed_MLG` | 1 | related names in the same family |
| `2E293168` | `HasEverPlayed_MP` | 1 | legacy setting and binary ID |
| `21FBFEE6` | `HasEverPlayed_SP` | 1 | legacy setting and binary ID |
| `0B40D708` | `HasEverSeen_CODAccount` | 1 | related names in the same family |
| `6E151495` | `HasEverSeen_CODAccountShared` | 1 | related names in the same family |
| `254E5462` | `HighVisibilityModeSoundAssist` | 1 | profile vocabulary and ordering |
| `E0AFDD69` | `InGameInputMethod` | 1 | profile vocabulary and ordering |
| `68D17E4E` | `InitialGameMode` | 1 | legacy setting and binary ID |
| `8F7C962B` | `InvertYawTouch` | 1 | archive proposal |
| `094DF470` | `IsSpNew` | 1 | archive proposal |
| `18C252B8` | `KioskFavoriteItems0` | 1 | archive proposal |
| `19C2544B` | `KioskFavoriteItems1` | 1 | archive proposal |
| `07EAFDA1` | `KioskFavoriteItems10` | 1 | archive proposal |
| `06EAFC0E` | `KioskFavoriteItems11` | 1 | archive proposal |
| `05EAFA7B` | `KioskFavoriteItems12` | 1 | archive proposal |
| `04EAF8E8` | `KioskFavoriteItems13` | 1 | archive proposal |
| `0BEB03ED` | `KioskFavoriteItems14` | 1 | archive proposal |
| `0AEB025A` | `KioskFavoriteItems15` | 1 | archive proposal |
| `1AC255DE` | `KioskFavoriteItems2` | 1 | archive proposal |
| `1BC25771` | `KioskFavoriteItems3` | 1 | archive proposal |
| `1CC25904` | `KioskFavoriteItems4` | 1 | archive proposal |
| `1DC25A97` | `KioskFavoriteItems5` | 1 | archive proposal |
| `1EC25C2A` | `KioskFavoriteItems6` | 1 | archive proposal |
| `1FC25DBD` | `KioskFavoriteItems7` | 1 | archive proposal |
| `10C24620` | `KioskFavoriteItems8` | 1 | archive proposal |
| `11C247B3` | `KioskFavoriteItems9` | 1 | archive proposal |
| `4FC49A3D` | `MantleAssistCheckAngleGamepad` | 1 | archive proposal |
| `75C4214A` | `MantleAssistCheckAngleKBM` | 1 | archive proposal |
| `D3F2A384` | `MantleAssistTacSprintOnlyGamepad` | 1 | device-specific family in adjacent records |
| `1426BFA3` | `MantleAssistTacSprintOnlyKBM` | 1 | device-specific family in adjacent records |
| `346B17CC` | `MantleAssistTacSprintOnlyTouch` | 1 | device-specific family in adjacent records |
| `28B0BF82` | `MountPullAwayDelayMovementTypeGamepad` | 1 | mount delay family and matching enum type |
| `99234598` | `MountReturnEnabledGamepad` | 1 | device-specific family in adjacent records |
| `05EA0C7F` | `MountReturnEnabledKBM` | 1 | device-specific family in adjacent records |
| `FA9A58E2` | `NotificationAlertChallenges` | 1 | seven consecutive notification records |
| `25A8F7F1` | `NotificationAlertChannelRequests` | 1 | seven consecutive notification records |
| `E70C0A87` | `NotificationAlertChannelWhisper` | 1 | seven consecutive notification records |
| `C56979B2` | `NotificationAlertFriendRequests` | 1 | seven consecutive notification records |
| `51086B6A` | `NotificationAlertGameMessages` | 1 | seven consecutive notification records |
| `728DAB31` | `NotificationAlertMyChannelMessages` | 1 | seven consecutive notification records |
| `34D2CDCE` | `NotificationAlertPartyRequests` | 1 | seven consecutive notification records |
| `D3297631` | `ParachuteAutoDeployBehaviorGpadPremium` | 1 | archive proposal |
| `E5A922AB` | `ParachuteAutoDeployBehaviorKBMPremium` | 1 | archive proposal |
| `A3F194CC` | `PercentCompleteMP` | 1 | archive proposal |
| `CDB8B769` | `PersonalWeapon` | 1 | archive proposal |
| `6ED97420` | `PlayerHudPromptsVisibility` | 1 | profile vocabulary and ordering |
| `066CA09B` | `PlaylistDetailsHide` | 1 | matching ID, alphabetical position and storage type |
| `C210C024` | `ReceiveGroupInviteNotifications` | 1 | related names in the same family |
| `B6E1CD8B` | `ReceiveGroupNewMessagesNotifications` | 1 | related names in the same family |
| `31C61B8C` | `Sound_hcomp_Curve0` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `32C61D1F` | `Sound_hcomp_Curve1` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `1CDFF0FD` | `Sound_hcomp_Curve10` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `1BDFEF6A` | `Sound_hcomp_Curve11` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `1ADFEDD7` | `Sound_hcomp_Curve12` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `19DFEC44` | `Sound_hcomp_Curve13` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `18DFEAB1` | `Sound_hcomp_Curve14` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `17DFE91E` | `Sound_hcomp_Curve15` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `33C61EB2` | `Sound_hcomp_Curve2` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `34C62045` | `Sound_hcomp_Curve3` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `2DC61540` | `Sound_hcomp_Curve4` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `2EC616D3` | `Sound_hcomp_Curve5` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `2FC61866` | `Sound_hcomp_Curve6` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `30C619F9` | `Sound_hcomp_Curve7` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `39C62824` | `Sound_hcomp_Curve8` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `3AC629B7` | `Sound_hcomp_Curve9` | 1 | 16 consecutive indices before Sound_hcomp_enabled |
| `4C5722D3` | `SprintRestoreGpad` | 2 | archive proposal |
| `1A90769B` | `SprintRestoreKBM` | 2 | archive proposal |
| `A06D4E49` | `SubtitlesFTUEVideo` | 1 | archive proposal |
| `34130DE5` | `SubtitlesUV` | 1 | archive proposal |
| `AD3D5351` | `TacticalADSResetBehaviorGpad` | 1 | device-specific family in adjacent records |
| `52D965B9` | `TacticalADSResetBehaviorKBM` | 1 | device-specific family in adjacent records |
| `2B1C307D` | `TextChatAlertSound` | 1 | matching ID, alphabetical position and storage type |
| `F2F42EAD` | `ThirdPersonParachuteCamActivation` | 1 | archive proposal |
| `BDCED84F` | `ToggleStaminaBar` | 1 | archive proposal |
| `623576FB` | `ToggleUseInteractEnableGpad` | 1 | device-specific family in adjacent records |
| `F8CC6E93` | `ToggleUseInteractEnableKBM` | 1 | device-specific family in adjacent records |
| `834CAB81` | `TwitchIdentityEnabled` | 1 | archive proposal |
| `6967B7E9` | `VehicleControlOptionIndexKillstreaksGamepad` | 1 | archive proposal |
| `D1B655EE` | `VehicleControlOptionIndexKillstreaksKBM` | 1 | archive proposal |
| `239EFDA1` | `ViewAccelerationBehaviorTouch` | 1 | archive proposal |
| `D5E7CBAD` | `AutoFireAtEnemyEquipmentGpad` | 1 | device family, order and type |
| `31AE0BC5` | `AutoFireAtEnemyEquipmentKBM` | 1 | device family, order and type |
| `BB87574C` | `callout_splash_callout_messaging_toggle` | 1 | splash family and legacy signatures |
| `99721E2B` | `callout_splash_category_down_dropdown` | 1 | splash family and legacy signatures |
| `5002CB52` | `callout_splash_category_down_toggle` | 1 | splash family and legacy signatures |
| `1666A016` | `callout_splash_visibility_preset` | 1 | splash family and legacy signatures |
| `12CD9E97` | `MeatShieldInputTypeGpad` | 2 | device family, order and type |
| `E8B99BBF` | `MeatShieldInputTypeKBM` | 2 | device family, order and type |
| `05F62D27` | `splashes_callout_body_shield_setting_wz` | 1 | splash family and legacy signatures |
| `676200AE` | `splashes_callout_contracts_setting_wz` | 1 | splash family and legacy signatures |
| `A32BBA64` | `splashes_callout_downs_setting_mp` | 1 | splash family and legacy signatures |
| `951E2CD0` | `splashes_callout_downs_setting_wz` | 1 | splash family and legacy signatures |
| `AEE0BA25` | `splashes_callout_eliminations_setting_wz` | 1 | splash family and legacy signatures |
| `FC6B16B3` | `splashes_callout_gulag_setting_wz` | 1 | splash family and legacy signatures |
| `67C1A225` | `splashes_callout_killstreak_use_setting_wz` | 1 | splash family and legacy signatures |
| `B41025AD` | `splashes_callout_redeployment_setting_wz` | 1 | splash family and legacy signatures |
| `FAA983D1` | `splashes_callout_revives_setting_wz` | 1 | splash family and legacy signatures |
| `BD75F75C` | `splashes_callout_special_pickups_setting_wz` | 1 | splash family and legacy signatures |
| `94200DDF` | `splashes_display_duration_setting` | 1 | splash family and legacy signatures |
| `D127D5ED` | `splashes_messaging_expander_preset` | 1 | splash family and legacy signatures |
| `823B40A3` | `splashes_update_bounty_setting_dmz` | 1 | splash family and legacy signatures |
| `9F69147A` | `splashes_update_circle_movement_setting` | 1 | splash family and legacy signatures |
| `41942AA7` | `splashes_update_contracts_setting_wz` | 1 | splash family and legacy signatures |
| `2AF2833E` | `splashes_update_gulag_setting_wz` | 1 | splash family and legacy signatures |
| `EEC8D140` | `splashes_update_killstreak_warnings_setting_wz` | 1 | splash family and legacy signatures |
| `8F2560A0` | `splashes_update_plunder_setting_wz` | 1 | splash family and legacy signatures |
| `51F40F5B` | `splashes_update_public_events_setting_wz` | 1 | splash family and legacy signatures |
| `D3935AB6` | `splashes_update_redeployment_setting_wz` | 1 | splash family and legacy signatures |
| `7554043F` | `splashes_update_resurgence_setting_wz` | 1 | splash family and legacy signatures |
| `96645C63` | `zmHealthbarVisible` | 2 | literal shared settings profile reference |
| `EF0CC5DE` | `codeOfConductAcceptedVersion` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/conditions.dec.lua#L6080) |
| `506B9FD7` | `codHQLastPlayedGame` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/codhqutils.dec.lua#L430) |
| `F904261A` | `emoteWheelPositionGpd` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/emoteutils.dec.lua#L200) |
| `18FF3277` | `emoteWheelPositionKbm` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/emoteutils.dec.lua#L202) |
| `6DDC7342` | `phoneVerificationRestartPending` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/fencesmschallenge.dec.lua#L179) |
| `FE9C1329` | `togglePingToStreakCycleUp` | 1 | [literal BO7 UI name](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/luiscorestreaklayer.dec.lua#L66) |

## Reproduce the checks

Run `python verify.py` from a checkout using Python 3.9 or newer. The script uses the standard library. It checks the ZIP checksum, all expanded archive members, the two field maps, every displayed value, and every accepted name. It does not require any live game files. The original COD26 binary streams are outside the public archive, so the separate binary comparison cannot be reproduced from the archive alone.
