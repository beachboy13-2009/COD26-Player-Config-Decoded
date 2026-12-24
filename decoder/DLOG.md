# End-of-match settings flags · December 22, 2026

The decoder annotates the main-profile integer `4772421C@0` (MatchEndShouldRecordDLogInt) as a **historical bitmask candidate**. Only the established COD26 main signature qualifies. The raw integer and access rules remain unchanged. The tab assignments below are explicit in the older SAT code. Confirming the same assignments in COD26 requires independent evidence.

| Bit | Mask | SAT settings group |
|---|---|---|
| 0 | 0x01 | Keyboard & Mouse |
| 1 | 0x02 | Controller and Gamepad Swap |
| 2 | 0x04 | Graphics |
| 3 | 0x08 | Audio |
| 4 | 0x10 | Interface and Color Customization |
| 5 | 0x20 | Account & Network |
| 6 | 0x40 | Accessibility |

The [SAT options writer](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/SAT_S6_Last/hash_22be0eb3af197100.lua#L1871-L1882) ORs the current tab flag into the saved integer. A [binding handler](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/SAT_S6_Last/hash_1a3d0f7a6354fe55.lua#L724-L731) calls that writer. The [flag table](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/SAT_S6_Last/hash_50dcfda7fb0d2cd5.lua#L13-L41) shares two bits between pairs of tabs. The [metrics reader](https://github.com/ProjectHiNAtyu/CoDs_Lua_Dump_IW8Plus/blob/cbb7ce5491742290524684f11cc0bd6edd8b9f6d/Sourcecode/SAT_S6_Last/hash_50dcfda7fb0d2cd5.lua#L374-L402) tests the bits, records the corresponding groups, then clears the mask. A separate elapsed-time branch uses LastDLogRecordOnFirstMatch to log all groups and clear the mask. That field is distinct from the still-unidentified timestamp candidate.

A mask cannot tell us how many times a control changed, which action set a bit, whether a changed value persisted, or whether the mask was cleared between two snapshots. The JSON retains unknown high bits. Negative integers are left uninterpreted.
