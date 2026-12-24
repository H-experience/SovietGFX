# Monorail and maglev infrastructure: every sprite id

Sources: OpenGFX `sprites/base/base-1005-rail-infra.pnml`, `base-1309-road-infra.pnml`, `base-2365-tunnels.pnml`,
`base-2437-bridges.pnml`, `base-4324-bridges-monolev.pnml`, `sprites/extra/*.pnml`; OpenTTD 16.0
`src/table/sprites.h`, `railtypes.h`, `track_land.h`, `station_land.h`, `rail_cmd.cpp` (DrawTrackBits),
`station_cmd.cpp`, `tunnelbridge_cmd.cpp`; climate grf tables `tools/sgfx/climate_pnml.py` (`_landscape_spriteindexes_*`).

The base rail types share one layout: monorail = rail id + 82, maglev = rail id + 164
(`RailTypeInfo::GetRailtypeSpriteOffset() = 82 * fallback_railtype`), for track, depots and stations.
Jobs: `tools/sgfx/jobs_mono.py` (model `infra_mono`, `models/infra_mono.py`); build `tools/sgfx/mono_build.sh`.

## Base grf

| What | Monorail | Maglev | Rail equivalent | Notes |
|---|---|---|---|---|
| Junction overlays X, Y, N, S, E, W (SINGLE_*) | 1087-1092 | 1169-1174 | 1005-1010 | composed from S/T layers (mono_post.py) |
| Plain pieces Y, X, N, S, E, W, X+Y | 1093-1099 | 1175-1181 | 1011-1017 | combined track + ground |
| Junction grounds (edge NE / SW / NW / SE free, all) | 1100-1104 | 1182-1186 | 1018-1022 | the plain ground only ([MONO_DESIGN.md](MONO_DESIGN.md), section 2) |
| Sloped pieces (slopes 8,4,1,2,14,7,11,13,12,6,3,9) | 1105-1116 | 1187-1198 | 1023-1034 | also used on half-tile foundations |
| Pairs N+S, W+E | 1117-1118 | 1199-1200 | 1035-1036 | |
| The 26 track sprites on snow (snow_offset 26) | 1119-1144 | 1201-1226 | 1037-1062 | arctic above the snow line |
| Depot (SE back, SE front, SW back, SW front, NE, NW) | 1145-1150 | 1227-1232 | 1063-1068 | ground is the X/Y track sprite (SE, SW) or grass |
| Station (station_land.h layouts 0-7 parts) | 1151-1168 | 1233-1250 | 1069-1086 | ground = plain X/Y track sprite (+82/+164) |
| Level crossings country (X, Y, X barred, Y barred) | 1382-1385 | 1394-1397 | 1370-1373 | SPR_CROSSING_OFF_X_MONO / _MAGLEV |
| Level crossings town | 1386-1389 | 1398-1401 | 1374-1377 | |
| Level crossings snow | 1390-1393 | 1402-1405 | 1378-1381 | |
| Tunnel portals (NE, SE, SW, NW: ground + roof) | 2373-2380 | 2381-2388 | 2365-2372 | SPR_TUNNEL_ENTRY_REAR_MONO / _MAGLEV |
| Tunnel portals snow | 2405-2412 | 2413-2420 | 2397-2404 | |
| Bridge heads (BTGEN: X/Y slope down/up, ramp X/Y up/down) | 4326-4333 | 4366-4373 | 2437-2444 | |
| Wooden bridge heads (BTWDN ramps, slopes) | 4352-4359 | 4392-4399 | 2537-2544 | |
| Wooden bridge middle Y, X | 4360-4361 | 4400-4401 | 2545-2546 | |
| Steel arch bridge (BTSGA) X, Y | 4324-4325 | 4364-4365 | 2499-2500 | |
| Suspension tiles Y A/B/D/C, X A/B/D/C, Y E, X E | 4334-4343 | 4374-4383 | 2469-2476, 2485-2486 | |
| Concrete bridge (= suspension tile F) X, Y | 4344-4345 | 4384-4385 | 2493-2494 | |
| Cantilever X beg/mid/end, Y end/mid/beg | 4346-4351 | 4386-4391 | 2507-2512 | |
| Girder bridge X, Y | 4362-4363 | 4402-4403 | 2553-2554 | |
| Tubular bridge X beg/mid/end, Y beg/mid/end | 2581-2586 | 2587-2592 | 2569-2574 | |

Shared with the railway (already ours, nothing to do): bridge front parts and pillars (2497-2498, 2503-2506,
2519-2528, 2549-2552, 2557-2568, suspension fronts/pillars), signals (1275-1290, extra signals), railway
fences (1301-1308). Monorail and maglev have no catenary.

## Climate grfs (ids 100000 + base = sub-arctic, 200000 + base = sub-tropic)

| Sub-arctic grf | Sub-tropic grf |
|---|---|
| 1087-1118 monorail overlays + track (tundra) | 1087-1118 (steppe), 1119-1144 monorail desert |
| 1175-1200 maglev track (tundra) | 1175-1200 (steppe), 1201-1226 maglev desert |
| 1382-1389 monorail crossings, 1394-1397 maglev country crossings | same + 1390-1393, 1402-1405 desert crossings |
| 2373-2388 tunnel portals | 2373-2388, 2405-2420 desert portals |

The maglev overlays 1169-1174 are not in the climate grfs (the base ones are used everywhere).

## Extra grf

| What | Index | Our id |
|---|---|---|
| extra-sloped-tracks.pnml (SPR_TRACKS_FOR_SLOPES_MONO/MAGLEV_BASE: path reservation on slopes 12, 6, 3, 9) | 4-7 monorail, 8-11 maglev | 95000-95007 |
| extra-bridge-decks.pnml BRIDGE_DECKS 6-11 monorail, 12-17 maglev | | not replaced: only drawn for NewGRF bridge layouts (tunnelbridge_cmd.cpp `is_custom_layout`) |
| GUI icons and cursors (2431, 2432, OTTD_GUI 63-74) | | not infrastructure, left as OpenGFX |
