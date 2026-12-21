# COD26 Presets · read-only menu ID reference

Offsets are decimal byte positions in the original binary. The expanded archive uses a text representation.

Each populated entry has an eight-byte little-endian menu ID and one raw code byte. The code mapping depends on the entry. Group names refer to the corresponding blocks in the sanitized text.

## Subtitles

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 38 | `5C0132B6F3CD6594` | 2 | `subtitles_sp` | menu name |
| 2 | 47 | `5C203BB6F3E8256E` | 0 | `subtitles_zm` | menu name |
| 3 | 56 | `5C451CB6F4070CFE` | 0 | `subtitles_ob` | menu name |
| 4 | 65 | `5C3B36B6F3FEE4A7` | 1 | `subtitles_br` | menu name |
| 5 | 74 | `5C4C36B6F40D57DA` | 1 | `subtitles_mp` | menu name |
| 6 | 83 | `251581E08F5EBEC2` | 1 | `subtitles_dmz` | menu name |

## Telemetry

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 93 | `146208491DAF721F` | 0 | `telemetryscorepermin` | menu name |
| 2 | 102 | `5C26A5FEF2E9CF43` | 1 | `telemetry_gpu_time` | menu name |
| 3 | 111 | `287098CB79049BF9` | 1 | `telemetry_packet_loss` | menu name |
| 4 | 120 | `5ED279DB9C79353F` | 0 | `telemetrylastkilldistance` | menu name |
| 5 | 129 | `7F1C945B17DC7DCE` | 0 | `telemetrykdratio` | menu name |
| 6 | 138 | `37B2FCFEDDC1EA38` | 1 | `telemetry_gpu_temp` | menu name |
| 7 | 147 | `4AFB610074B6BBDA` | 1 | `telemetry_input_latency` | menu name |
| 8 | 156 | `390DB8365F12D8FE` | 1 | `telemetry_bandwidth` | menu name |
| 9 | 165 | `26A241247452FC59` | 1 | `telemetry_hitch_severity` | menu name |
| 10 | 174 | `3E4787FBB8A400FC` | 1 | `telemetry_gpu_clock` | menu name |
| 11 | 183 | `5A245AEE98CFD313` | 2 | `telemetry_server_latency` | menu name |
| 12 | 192 | `5A1D9379B0410E6A` | 2 | `telemetry_battery` | menu name |
| 13 | 201 | `20A3A6AA5C0DADC5` | 1 | `telemetry_system_clock` | menu name |
| 14 | 210 | `690F57A17B2F8C5F` | 2 | `telemetry_fps_counter` | menu name |
| 15 | 219 | `2D38E00F3F8FB9F8` | 1 | `telemetry_vram_counter` | menu name |
| 16 | 228 | `2A443612CE4BB517` | 1 | `telemetry_cpu_time` | menu name |

## Updates

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 338 | `6F55DD06BFB917C2` | 1 | `splashes_update_category_redeployment` | menu name |
| 2 | 347 | `480C76C3F21B03F6` | 1 | `splashes_update_category_killstreak_warnings` | menu name |
| 3 | 356 | `160DA95D2444AB04` | 1 | `splashes_update_category_circle_movement` | menu name |
| 4 | 365 | `14000EA9EFEC7A31` | 1 | `splashes_update_category_resurgence` | menu name |
| 5 | 374 | `3AB6D7BDCE1338E2` | 1 | `splashes_update_category_plunder` | menu name |
| 6 | 383 | `5B945CB2198B6AE8` | 1 | `splashes_update_category_gulag` | menu name |
| 7 | 392 | `05EC4ADEF4A4C963` | 1 | `splashes_update_category_contracts` | menu name |
| 8 | 401 | `0F3D9811FD3F989F` | 1 | `splashes_update_category_public_events` | menu name |

## Quality

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 612 | `2C5AAC0AFC7649E8` | 3 | `model_quality` | menu name |
| 2 | 621 | `6DC4997B9F974C1A` | 3 | `shader_quality` | menu name |
| 3 | 630 | `6763BF8598117C2F` | 4 | `ssr` | menu name |
| 4 | 639 | `215229FCA2C12A19` | 1 | `texture_res` | menu name |
| 5 | 648 | `79601472AA373809` | 5 | `weather_grid_volume_quality` | menu name |
| 6 | 657 | `2A494181411C31FB` | 1 | `depth_of_field_pc` | menu name |
| 7 | 666 | `10E59B7C7B146729` | 2 | `weapon_blur_pc` | menu name |
| 8 | 675 | `3C57F5D3CBB81893` | 5 | `shadow_quality` | menu name |
| 9 | 684 | `0F8FF76B86074B2E` | 3 | `tex_filter_aniso` | menu name |
| 10 | 693 | `1FE37D0DC1E1465B` | 100 | `resolution` | menu name |
| 11 | 702 | `720DA33EDB271572` | 1 | `water_quality` | menu name |
| 12 | 711 | `3966393E783ACAC1` | 5 | `ambient_occlusion` | menu name |
| 13 | 720 | `73EDBA8555DC967D` | 1 | `dxr` | menu name |
| 14 | 729 | `42521ED9E7AA97F4` | 2 | `bullet_impact` | menu name |
| 15 | 738 | `5BD984DB3C28A83E` | 2 | `screen_space_shadows` | menu name |
| 16 | 747 | `6DA481393AC355CD` | 4 | `particle_quality` | menu name |
| 17 | 756 | `5B0B6ABBDEA299F3` | 1 | `motion_blur_pc` | menu name |
| 18 | 765 | `2C856B011780C4A7` | 2 | `shading_quality` | menu name |
| 19 | 774 | `14BBD90E0A991EC6` | 3 | `deferred_physics_quality` | menu name |
| 20 | 783 | `77419DABFA97124C` | 3 | `volumetrics_quality` | menu name |
| 21 | 792 | `657E73B355AB955C` | 5 | `terrain_quality` | menu name |
| 22 | 801 | `24D840E1F996D568` | 2 | `reflection_probes_quality` | menu name |
| 23 | 810 | `6E3720BA754AE7C6` | 3 | `shadow_filtering_quality` | menu name |
| 24 | 819 | `656F732710BE86C1` | 2 | `streaming_quality` | menu name |

## Callouts A

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 838 | `1BF20EEE37C9AF08` | 1 | `splashes_callout_category_downs_mp` | menu name |

## Callouts B

| Slot | Offset | ID | Code | Token | Evidence |
|---:|---:|---|---:|---|---|
| 1 | 929 | `546C3E39AEE53C48` | 1 | `splashes_callout_category_special_pickups` | menu name |
| 2 | 938 | `0E6EC52E178DF86F` | 1 | `splashes_callout_category_revives` | menu name |
| 3 | 947 | `4A9EC958D5AF1275` | 1 | `splashes_callout_category_gulag` | menu name |
| 4 | 956 | `18D7ACC9F81DD1E5` | 1 | `splashes_callout_category_eliminations` | menu name |
| 5 | 965 | `623E02108BE328DD` | 1 | `splashes_callout_category_redeployment` | menu name |
| 6 | 974 | `1BA710EE3789C6F4` | 1 | `splashes_callout_category_downs_wz` | menu name |
| 7 | 983 | `266DC915939B7DD5` | 1 | `splashes_callout_category_killstreak_use` | menu name |
| 8 | 992 | `736396CCDC5EC51E` | 1 | `splashes_callout_category_contracts` | menu name |

