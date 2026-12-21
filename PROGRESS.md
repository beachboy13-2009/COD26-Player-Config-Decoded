# Decoding progress · December 20, 2026

The first field map identified 692 records. The current map identifies 795 of 953 records (83.4%), with 154 distinct IDs still open. Each update below was checked against the 32-bit field ID and the record's position, suffix and two descriptors in the supplied binary reference. The [updated text views](decoded/) keep the original values and show the matched name beside its ID.

## What changed

- The archive already proposed 47 exact spellings in comments. Rechecking them recovers 49 records because two names recur in the PM store.
- Three consecutive lists match `CustomLoadScreensFavoriteItems_` followed by `DMZ`, `MW` or `WZ` and a digit from 0 through 9. All 30 hashes match in file order.
- The sequence near `HasEverSeen_CODAccountOTP` includes four `HasEverPlayed_` fields and two additional `HasEverSeen_` fields. These matches alone reveal nothing about server-side use.
- Seven consecutive notification IDs share the prefix `NotificationAlert`. A related pair matches group invitation and message notifications.
- An [older COD Engine Research profile enumeration](https://codresearch.dev/index.php/Category:Save_Data) corroborates five of the spellings marked as legacy matches below. Their presence in this profile was checked separately.

## How to read the results

The lowercase FNV-1a check is documented in [FORMAT.md](FORMAT.md). It cannot establish capitalization or guarantee uniqueness. Multiple strings can share an ID. The new directory includes candidates supported by an existing proposal, a related set of fields, a legacy name, or the field's position and data type. Ambiguous matches remain open. Original comments in the CSV and JSON are preserved as historical evidence, even when a proposed spelling now passes the hash check.

## Added names

| ID | Spelling | Records | Evidence |
|---|---|---:|---|
| `09677993` | `AppearOffline` | 1 | archive proposal |
| `BD36F045` | `ArachnophobiaMode` | 1 | archive proposal |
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
| `C210C024` | `ReceiveGroupInviteNotifications` | 1 | related names in the same family |
| `B6E1CD8B` | `ReceiveGroupNewMessagesNotifications` | 1 | related names in the same family |
| `4C5722D3` | `SprintRestoreGpad` | 2 | archive proposal |
| `1A90769B` | `SprintRestoreKBM` | 2 | archive proposal |
| `A06D4E49` | `SubtitlesFTUEVideo` | 1 | archive proposal |
| `34130DE5` | `SubtitlesUV` | 1 | archive proposal |
| `F2F42EAD` | `ThirdPersonParachuteCamActivation` | 1 | archive proposal |
| `BDCED84F` | `ToggleStaminaBar` | 1 | archive proposal |
| `834CAB81` | `TwitchIdentityEnabled` | 1 | archive proposal |
| `6967B7E9` | `VehicleControlOptionIndexKillstreaksGamepad` | 1 | archive proposal |
| `D1B655EE` | `VehicleControlOptionIndexKillstreaksKBM` | 1 | archive proposal |
| `239EFDA1` | `ViewAccelerationBehaviorTouch` | 1 | archive proposal |

## Reproduce the checks

Run `python verify.py` from a checkout using Python 3.9 or newer. The script uses the standard library. It checks the ZIP checksum, all expanded archive members, the two field maps, every displayed value, and every accepted name. It does not require any live game files. The original COD26 binary streams are outside the public archive, so the separate binary comparison cannot be reproduced from the archive alone.
