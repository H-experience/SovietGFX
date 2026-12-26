# Sprite map: which id is what, and where it is made

Find your sprite here, then its job, then the model function that draws it.

```bash
. tools/sgfx/env.sh
# the job of a sprite: model, kind, stage
python3 -c "import sys; sys.path.insert(0, 'tools/sgfx'); import jobs; print(*[j for j in jobs.JOBS if j['id'] == 1488])"
# a picture of all sprites of an area (town vehicles terrain water infra industry climates), with their ids
python3 tools/sgfx/climate_z4sheet.py qa/town.png $(python3 tools/sgfx/rebuild_plan.py all --only town) --cols 16 --z 1
```

`model` is a file in `tools/sgfx/models/`, `kind` the function or branch in it (`grep -n '"izba"' tools/sgfx/models/bld.py`).
Many jobs come from loops, so searching the job files for an id often finds nothing.

## Id blocks

- Below 5000: the original game's sprites (base grf).
- `100000 + base` (sub-arctic) and `200000 + base` (sub-tropical): sprites that a climate grf replaces. `climate_pnml.py`
  writes them into `arctic.pnml` and `tropic.pnml`; its `MIRROR` table reuses a base sprite unchanged.
- 90000 and up: sprites of the extra grf. The number only names our files; the job's `extra=(file, n)` says which sprite it replaces.
  Used blocks: 90000 water, 91000-92089 rail, road, foundations, 93000 trams, 94000 airports, 95000 monorail, 97000 small things and icons.

## The table

| Area | Ids | Jobs | Models / generator |
|---|---|---|---|
| Town houses (temperate) | 1421–1575, 4405–4417 (without the grounds below) | jobs.py, jobs_town.py | models/bld.py, town.py |
| Plots, yards, building sites, lawns of all buildings | among 1424–1574, 4418–4486, 4570–4580, farm grounds 2106–2116, 2077, 2173, HQ 2603–2617, airfield 2636–2675 + climate copies (all in `lots_spec.py`) | lots_spec.py | models/lots.py, lots.py |
| Monuments, parks, company statue | 1454–1457, 2632 (tropic copies 201454, 201455) | jobs.py, climate_jobs_houses.py | models/monuments.py (list), mon_square.py, mon_memorial.py, sculpt_a.py |
| Ground: grass, clear, rough, rocky (second set 4042–4060), concrete | 3924–4060, 1420; the same concrete as paved plots: 1536–1544, 1562, 1564, 4404, 4434, 4458, 4462 | jobs_terrain.py, jobs_town.py, climate_jobs_houses.py | terrain_gen.py (painted), terrain_grass.py, terrain_meadow.py, terrain_rough.py |
| Fields | 4126–4296 | jobs_terrain.py | climate_terrain.py (painted; `rebuild_all.sh --only climates`, not `terrain`), terrain_fields.py |
| Field fences and hedges | 4090–4125, 104102–104107, 204102–204107 (Action A in the extra grf) | jobs_terrain.py | models/terrain_fences.py |
| Snow and desert ground | 4493–4568 (snow), 204493–204568 (desert) | climate_jobs_terrain.py | climate_terrain.py (painted) |
| Trees (all sets), roadside tree | 1576–1946, 4626 | jobs_terrain.py, climates | models/wood_trees.py (broadleaves, pine, larch, roadside lime and poplar), terrain_trees.py and climate_trees.py (spruce, Siberian pine, juniper, arctic roadside spruce) |
| Roads, lights, road works | 1313–1350, 1406–1407, 1414–1419 | jobs_infra.py | models/infra.py, infra_bld.py |
| Track, fences, crossings, depots | 1005–1036, 1301–1308, 1370–1377, 1063–1068, 1408–1413 (road depot) | jobs_infra.py | models/infra_rail.py, depots.py, infra_bld.py |
| Signals (base), stations, bay stops | 1275–1290, 1069–1086, 2692–2723 | jobs_infra.py | models/infra*.py, infra_station.py |
| Snow and desert track, roads, crossings, tunnel portals | 1037–1062, 1351–1369, 1378–1381, 2397–2404, 2421–2428 + climate copies | climate_jobs_infra.py | models/climate_infra.py |
| Tunnels, bridges | 2365–2372, 2389–2396, 2437–2580 | jobs_infra.py | models/infra_tunnel.py, infra_bridge.py |
| Monorail, maglev: track, stations, depots, crossings, tunnels, bridges | 1087–1250, 1382–1405, 2373–2388, 2405–2420, 2581–2592, 4324–4403, extra 95000–95007 (all listed in [MONO_IDS.md](../design/MONO_IDS.md)) | jobs_mono.py | models/infra_mono.py |
| Industries (temperate) | 2011–2183, 2293–2340 | jobs_industry.py | models/industry_*.py |
| HQ, transmitter, lighthouse, airports, docks, ship depot | 2601–2691, 2727–2732, 4070–4075, extra 94000–94015 | jobs_industry.py | models/industry_objects.py, industry_airport.py (also docks and `ship_depot`: three pieces cut from one model) |
| Road vehicles | 3092–3611 (8 directions each) | jobs_vehicles.py | models/veh.py, trucks.py, vparts.py |
| Trains, wagons | 2733–3016 | jobs_rail.py | models/rail.py, rail_loco.py, rail_future.py ([how the engines differ](design.md#how-the-engines-differ)) |
| Arctic / tropic lorries, wagons, locomotives | inside 2757–2904, 3017–3072, 3140–3667 (base grf, not climate copies) | climate_jobs_vehicles.py | models/climate_vehicles.py |
| Ships, aircraft (+ rotors) | 3669–3700, 3741–3904 | jobs_rail.py | models/ships.py, planes.py |
| Sea, shores, rivers, canals, sea rocks | 4061–4069 + extra 90000–90411 | jobs_water.py | water_gen.py (painted) |
| Catenary, extra signals, drive-through stops, one-way, waypoints, foundations | extra 91000–92089, base 990–1003, buoy 693 | jobs_extra.py | models/extra_*.py, extra_found.py; buoy: models/industry_objects.py |
| Trams, sloped track, locks, aqueducts | extra 93000–93407 | jobs_trams.py | models/trams*.py |
| Rail waypoint, snowy locks, disaster vehicles | extra 97000–97105, base 3905–3923 | jobs_small.py | models/extra_waypoint.py, trams_locks.py (snow=), disaster.py |
| Smoke, sparks, explosions | 3073–3089, 3701–3740 | jobs_industry.py | models/effects.py |
| Toolbar icons and cursors of buildings, bridge list, airport previews | about 60 base ids, extra 97120–97138 (list: `icons.py`) | – | icons.py: puts the current 4x sprites together and scales them. **Run it again after changing a depot, station, stop, bridge, tunnel, airport, dock, HQ, lighthouse or transmitter** (12 s, no Blender) |
| Shared helpers | | | roofs.py (slate, iron, felt, chimneys), site.py (building sites), industry_detail.py (fans, hoppers, cranes, railings), treeplace.py (trees and shrubs inside other sprites: the TOWN shapes of wood_trees.py, the spruce of terrain_trees.py, the conifers of climate_trees.py), infra_shade.py (side shading) |
| Sub-arctic / sub-tropical (houses, industries, terrain, climate copies) | 100000+ / 200000+, 4418–4625, 2161–2172, 2184–2292, 2341–2364 | jobs_climates.py, climate_jobs_*.py | models/climate_*.py, climate_terrain.py |

## Stations

A rail station has four tile types per axis, chosen by `RailStationTileLayout` in station_cmd.cpp; the parts are in station_land.h. The numbers are
the railway's; monorail + 82, maglev + 164. X axis first, then Y.

| Tile | Rear platform | Front platform | Roof | Glass (transparent child) | Where |
|---|---|---|---|---|---|
| bare | 1070, 1071 | 1072, 1069 | | | both ends of stations longer than 4, the first platform of an odd number, stations 1 tile long |
| building | 1073, 1074 | 1072, 1069 | | | once: middle of the first platform of an odd number, or the middle platform of a station 1 tile long |
| A | 1076, 1077 | 1072, 1069 | 1079, 1080 | 1083, 1084 | platforms 1, 3, 5 … of an even number, 2, 4, 6 … of an odd one |
| B | 1070, 1071 | 1078, 1075 | 1081, 1082 | 1085, 1086 | the platforms between |

- Players who build platform by platform get a *building* on every platform, all in one line. It must bear that.
- The front of B and the rear of the next A are one island: they carry the two halves of its canopy. The islands between A and B are open, and use the
  bare tile's platforms, so nothing roof-like can stand there. The first rear and the last front platform get half a canopy.
- The game draws rear platform, train, front platform, roof. The roof's box starts 16 units up; ours hang lower, which is safe
  as long as they stay inside the tile and over the platform only. The glass is unused, but the slot must hold a sprite: one dot.
- Catenary pylons stand only on bare and building tiles.

`station_sheet.py OUT.png x:4x5 y:8x6:one` lays out whole stations with trains from the current sprites; `station_ai` builds them [in the game](testing.md#stations).

## What an original sprite is

Read the comments in `sprites/base/*.pnml`, then OpenTTD's tables:
[src/table](https://github.com/OpenTTD/OpenTTD/tree/master/src/table) (the set follows 16.0): `town_land.h` for houses, `sprites.h`,
`track_land.h`, `road_land.h`, `industry_land.h`, `engines.h`. `python3 tools/sgfx/extra_sprites.py FILE` prints the extra-grf numbering.
