# Experimental camera and input controls

In the [editor](README.md), turn on **Experimental edits** and confirm. Use **Developer details** to inspect the Experimental page, search by ID and check the saved version. Review one change at a time. Enter stored units in the numeric fields. Use Undo to remove a draft. Check the generated readback before considering a swap.

The [experimental catalog](experimental.tsv) covers 44 exact signatures in section 1 of `g.cod26.1.0.b`. See the [generated breakdown](../data/README.md#editor-access) for overlap with standard access. Changed descriptors, suffixes, tags or widths can disqualify a record. The two ping delay integers at `@1` are distinct from the strings at `@2`. An accepted numeric input can still be reset by the game.

## How to read the guides

The November 2025 and October 2026 option registries agree on all 19 primary camera sliders and the Weapon FOV declaration. The abbreviated numeric keys are interpreted as endpoints. The step is explicit. The editor uses the following **inferred offline limits** for 22 fields, including three paired fields. A number box can take intermediate values within these limits. The slider step describes the historical menu.

| Family | Historical display | Stored range | Stored slider step |
|---|---:|---:|---:|
| Aerial transition minimum and maximum | 0.05–2 | 0.05–2 | 0.05 |
| Aerial and freecam horizontal and vertical movement smoothing | 1–10 | 0.1–1 | 0.005 |
| Aerial rotation | 10–30 | 0.5–1.5 | 0.0025 |
| Aerial speeds and freecam horizontal speed | 10–100 | 0.1–1 | 0.01 |
| Freecam vertical speed | 10–100 | 0.1–1 | 0.005 |
| BR horizontal speed | 10–200 | 0.1–2 | 0.01 |
| BR vertical speed | 10–200 | 0.1–2 | 0.005 |
| Freecam and orbital mouse and gamepad rotation smoothing | 1–10 | 0.5–5 | 0.025 |
| Freecam default field of view | 60–120 | 60–120 | 1 |
| Freecam fast and slow factors | Same as stored | 1.1–2.5 and 0.1–0.9 | 0.1 |
| BR fast and slow factors | Same as stored | 1.1–10 and 0.05–0.95 | 0.1 and 0.05 |

Five historical actions each write two fields. The pairs are freecam mouse/gamepad sensitivity, orbital mouse/gamepad sensitivity, freecam mouse/gamepad rotation smoothing, orbital mouse/gamepad rotation smoothing and the two aerial transition durations. Each editor action targets one record. To mimic a paired write, explicitly select both values. The tool does not enforce cross-field dependencies.

**Discrete controls**  
 WeaponFOVScale uses the inferred steps −10, 0 and 10. WalkMoveScale uses the historical values 0.3, 0.49 and 0.7. BO7 explicitly compares the first two and the same option token in the older SAT table supplies all three. ThirdPersonADSCorrectionLockOnGpad is a Boolean. No gameplay or label ordering is implied.

**Eleven advisory sliders**  
 These estimates guide the slider. Their endpoints do not restrict the number box.

- Freecam sensitivity displays stored × 400 and orbital displays stored × 300. Older IW9 data suggests menu ranges of 0.1–2 and 0.1–2.5 respectively, in steps of 0.1. Each covers mouse and gamepad separately. BO7 supplies the conversions. Its registry lacks matching endpoint declarations for these two actions.
- Vertical touch sensitivity uses a tentative 0.1–1 guide, step 0.001, from older mobile settings.
- Horizontal and vertical custom sensitivity plus four touch multipliers borrow 0.1–4 in steps of 0.05 from related stick and ADS controls. The descriptors differ. There is no demonstrated link to active controller aiming.

**Eight number boxes without sliders**  
 The two ping delays, horizontal touch sensitivity, aerial yaw, camera smoothing, orbital base distance, vertical offset and player movement smoothing lack reliable paired bounds. Camera_smooth_factor and Aerialcam_yaw remain candidate spellings. The ping wheel dropdown indices are unsuitable as raw delays. Double-tap ping has separate keys. Signed trial values are allowed for yaw, vertical offset and the Weapon FOV choices. Other numbers must be nonnegative. These are limits enforced by the editor.

## Evidence and limits

- [BO7 conversions](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L776-L786) and [camera actions](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L5671-L5742). Match option tokens to [the checked-in projection](../decoder/option_registry.tsv) and [both source registries](../decoder/sources.json). For factors with no matching conversion we assume identity.
- [Weapon FOV](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L5000-L5002), [walk comparison](https://github.com/ate47/bo7-source/blob/41dc0230522e3a7c0fab3d9d8b68f923e4287907/src-2025-11-10/luafile/ui/utils/optionsdata.dec.lua#L5613-L5637) and [older walk table](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/SAT_S6_Last/hash_5631130965d2b5cf.lua#L4890-L4907).
- [Legacy camera declarations](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/IW9_Latest/ui/playerSettingsEditor/OptionsDataGenerated.dec.lua#L17281-L17368) and [touch declarations](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/IW9_Latest/ui/playerSettingsEditor/OptionsDataGenerated.dec.lua#L13501-L13530). Several decimal literals in these decompilations appear to have swapped 32-bit halves. Interpreting a binary64 value after exchanging the two halves recovers 0.1, 2.5 and 0.001 for the affected bounds and steps. The same operation independently reproduces all three known walk values in BO7. This is an inference specific to anomalous literals. The horizontal touch maximum remains unclear.

The separate experimental request is checked against the catalog again on the server. Exact donor selections keep the donor route. A record may appear in only one operation per trial. The audit records the basis of experimental changes. Byte equality, reverse reconstruction and replay verify the copied files. Game acceptance, persistence and effects require independent observations. Keep private ZIPs, reports and screenshots out of Git.
