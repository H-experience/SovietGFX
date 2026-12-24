# Making a themed OpenTTD base set from this repo

SovietGFX is an OpenTTD **base graphics set**: a fork of OpenGFX in which about 4900 sprites are replaced by
our own renders, at 8bpp plus 32bpp with 1x/2x/4x zoom. A base set is client-only, so it works on any
vanilla server. Everything here is generated from Python: Blender models for buildings and vehicles, and
painted 2D tiles for ground and water. Another theme (cyberpunk, Wild West, Mars colony…) can therefore
reuse the whole pipeline. Change the materials and colours, the global grade and the light, and add new
models where the shapes must change.

This file is the map. Read it before touching anything; every pitfall below cost us hours.

| Section | |
|---|---|
| 0 | QA, check savegames, reviews, responsibility: **read this first** |
| 1, 2 | how the build works; which sprite id is what, and where its job and model live |
| 3 | making a new theme |
| 4, 11, 12 | alignment rules; design rules; what a base set can't do |
| 5, 8, 9 | test tools; bugs that only show in a running game; what was never verified |
| 6, 10 | build and test traps; working with several agents |
| 7 | releasing |

## 0. Quality comes first (read this before anything else)

### 0.1 QA is the most important part

Generating sprites is the easy part: a full set of first drafts takes a night. Quality comes from **looking at the
sprites in the running game**, again and again, by people and by independent reviewers who did not make them. Plan more
time for that than for making sprites.

- A sprite sheet proves nothing about seams, offsets, flicker, scale, repetition or palette. Look in game: 1x 32bpp first
  (that is how people play), then 1x 8bpp, then 4x, in every climate you replace.
- The author of a sprite is a poor judge of it. Nearly every review of 1.2 found real defects in work its author had called done.
- A check only counts if the picture shows the thing being checked (section 10).
- Don't stop at "it works": compare with OpenGFX at the same tile. If ours isn't clearly better, keep OpenGFX's.

### 0.2 Check savegames: show exactly what changed

Playing a random map and hoping to meet the new sprites wastes the tester's time. For each round of work, build
savegames that contain exactly the changed things, laid out so that nothing is missed. For 1.2 these were:

| Save | Contents |
|---|---|
| Track yard | a loop with stations, depots, crossing, bridge, tunnel, hump, signals and trains; all 63 flat track combinations, spaced apart; real layouts (crossed double tracks, crossovers, half-tile foundations); a **connection patch**: each row has a connected piece on the left and the same pieces deliberately *not* connected on the right |
| Industries, one per climate | every industry of the climate in a grid, every airport type that fits, docks on all four sides, ship depot, HQ |
| Towns, one per climate | a big city with roadside trees, three villages with small houses, statue, HQ |

With them goes a **README that lists the tile coordinates** of everything ("level crossing: 141,91"). The tester jumps
there with `scrollto X Y` in the console, reviewers aim their screenshots at the same tiles, and a "before" and
"after" picture shows the same spot.

A savegame doesn't store the base set: it loads with any graphics. So build the saves with OpenGFX **while the new sprites are
still being made**, and use the same files for the old release, the new build and OpenGFX.

How to build one (our scripts are not in the repo; `tools/sgfx/showcase_gs`, `monoai` and `junction_ai` are similar):
1. Write a game script that lays everything out and logs `PLACED name at x,y` for each thing, `FAIL what: error` for each
   failed command, and `DONE` at the end. The coordinates in the README come from that log.
2. Start OpenTTD offscreen (`SDL_VIDEODRIVER=offscreen`, `-v sdl -s null -m null`, a throwaway home folder) on a new map with a
   fixed seed (`-G`), few towns, no random industries, infinite money and high terraform limits.
3. Wait for `DONE`, let a few months pass so that trains run and houses finish, then `save` from a scheduled console script.
4. Read the log for `FAIL`, then **load the save and look at a screenshot of every part**.

Traps:
- **No AI companies in the save.** On a machine where that AI isn't installed, the game reports errors and pauses. Let the game script
  build as the player's own company (`GSCompanyMode` with the first valid company); a missing game script only
  gives a harmless log line.
- One big `LevelTiles` stops at the terraform limit: level in 8 x 8 chunks. Demolishing near a town ruins the rating,
  and a town takes only a limited number of airports: build far from towns, or loosen both settings.
- Some things need the right place: arctic forest above the snow line and farm below it, sub-tropical plantations and
  lumber mill off the desert, an oil rig on real sea. Maglev needs a year around 2030.
- Town houses are random. Don't promise a building in the README that may not be there.

### 0.3 The review process

1. **Author.** Makes the change on a branch of their own and looks at it in game.
2. **Independent review, per branch.** Someone else (a person or another agent) gets the branch and the rules, not the author's
   conclusions. They build it from a **clean clone** (`git clone --branch X`, then `make bundle_tar`), look at the same
   tiles in the branch, the last release and OpenGFX, run the flicker and audit tools (section 5), and write a report: verdict,
   findings ranked by severity, each with a picture, a sprite id and a proposed fix, plus what was *not* checked.
3. **Fixes** by the author, then the same checks again.
4. **Whole-set critic.** After the merges, a fresh reviewer looks at the complete set as a sceptical long-time player would:
   **1x first**, then 4x, next to OpenGFX at the same tiles. This finds what no branch review can: areas that don't fit each other.
   The first critic round of 1.2 had 30 findings. The second, after a round of fixes, counted 12 fixed, 16 partly fixed
   and 2 open, and added 27 new ones.
5. **Repeat** until the critic finds nothing serious. Fixes to the critic's findings are new work and need a review too.

What reviews of 1.2 caught after the author had finished: a branch that didn't build from git because sprite files were
untracked, an 8bpp change that turned towns grey, black holes in trees, an airport test that had never built an airport, and
"a few pixels" of false track that were 7162 when counted.

**Blind tests** work well for readability: show a reviewer a picture of random connected and disconnected track with
labelled ends, and let them say which are connected before they see the answer.

**Check feedback against sources**, whether it comes from players, reviewers or an AI. Most of it is right, some only half:
- "Roofs should be dark": true for flat bitumen roofs, wrong for pitched ones (grey slate, painted iron).
- "Make the panel tower a 22-25 storey P-3": that series has 16 or 17 storeys.
- "Round bales are western": the Soviet Union made them too; only the perfect grid was wrong.

Note the source with the decision (docs/design/ROOF_RESEARCH.md is an example), and mark what is only an estimate.

### 0.4 Responsibility

A base set on BaNaNaS shows up in the game's own **base graphics menu**, next to OpenGFX. Many players see it.

- **Don't rush the first release.** SovietGFX 1.0 went out after one night of work; players found cut-off
  sprites, inconsistent storey heights, too-bright roofs, mis-facing signals, flickering tiles and junction
  artefacts within hours. Start at **0.x**, label it work in progress, and only call it 1.0 when it holds up.
  BaNaNaS never lets a version number go down again.
- **Be open about how it was made.** Say plainly in the description, the README and your posts that the
  set was made with AI help and how. Hiding it costs far more trust than saying it.
- **Listen and fix.** Take player feedback seriously, answer it, fix what is right, and say what you can't fix
  (section 12) and why. Keep a backlog (docs/BACKLOG.md) and section 9 of this file honest.
- **Respect the OpenTTD team and community.** Keep the GPL and the OpenGFX credits, follow BaNaNaS rules,
  and if the developers set rules for base sets or AI-made content, follow them. The OpenTTD engine repository
  asks people not to submit AI-generated issues or pull requests: don't.

## 1. How the build works

```
OpenGFX's nml sources (sgfx*.pnml, sprites/base, sprites/extra, …)
        │
        ▼
scripts/nmlc_override.py   ← wraps NML's compiler (Makefile.config: NML := python3 scripts/nmlc_override.py)
   • base grf:     splices our sprites (sprites/soviet/soviet.pnml) in place of OpenGFX's, by sprite id
   • extra grf:    replaces the n-th real sprite of a sprites/extra/*.pnml file (jobs with extra=(file, n))
   • the GRADE:    every OpenGFX image still used is remapped through a 256-colour LUT (GRADE_* constants)
   • the FINISH:   tools/sgfx/finish.py, applied to every image NML opens under sprites/soviet/ (committed files
                   never change): the 8bpp sprite is re-coloured from the 32bpp 1x sprite (OKLab nearest colour,
                   so both blitters show the same colours; buildings, vehicles and trees stay flat with no dither,
                   near-greys take a neutral entry, only painted ground and water get a regular tint/grey
                   dither), ground tiles get smooth 2x/4x outlines,
                   and company-colour sprites lose the lavender fringe round CC panels at 1x/2x
   • climate grfs: sgfxc_arctic.pnml / sgfxh_tropical.pnml end with #include sprites/soviet/{arctic,tropic}.pnml
        │
        ▼
grf files + sovietgfx.obg  →  make bundle / make install
```

Our sprites come from **jobs**. One job is one sprite id plus a recipe for making it:

```
tools/sgfx/jobs.py          add(sid, model, args=dict(...), cc=True, dir=0..7, scale=, alpha=, flags=, extra=(file, n))
  ├─ jobs_town.py, jobs_vehicles.py         houses and road vehicles
  ├─ jobs_terrain.py  jobs_infra.py  jobs_industry.py  jobs_rail.py
  ├─ jobs_water.py    jobs_extra.py  jobs_trams.py      jobs_mono.py (monorail, maglev)
  └─ jobs_climates.py + climate_jobs_*.py
```

There are four ways to make a sprite, and every job uses exactly one of them:

| How | Used for | Command |
|---|---|---|
| **Blender render** (`tools/sgfx/render.py` runs `models/<model>.py: build(**args)`) | houses, industries, vehicles, trees, stations, bridges | `blender -b -P tools/sgfx/render.py -- OUTDIR IDS…` then `palettize.py OUTDIR IDS…` |
| **Render, then composite over the grass** | roads, track, crossings, tunnels: anything lying on the ground | `tools/sgfx/infra_build.sh MODEL…` (render, `infra_post.py`, palettize); monorail and maglev: `mono_build.sh` |
| **Lot: render, then `lots.py` lays the landscape's ground under it** | house plots, gardens, building sites, farm yards, well pads, HQ and airport lawns, stadium pitches (list: `lots_spec.py`) | as a Blender render: `palettize.py` calls `lots.py`. After a ground repaint only `tools/sgfx/lots.py` (no Blender) |
| **Painted in 2D (no Blender)** | ground tiles, fields, water edges, sea, foundations | `terrain_gen.py`, `water_gen.py`, `extra_found.py`, `climate_terrain.py` |

**Never** run `render.py` on painted ids: their models (`terrain_ground`, `water_painted`, `extra_found`) build nothing.
`tools/sgfx/rebuild_all.sh` knows which job goes which way and re-makes everything except the monorail and maglev junction
overlays: run `tools/sgfx/mono_build.sh` after it.

### Lots: lawns and yards that belong to the landscape

A plot must never have a lawn colour of its own: a hard green diamond makes every house look pasted on. `tools/sgfx/lots_spec.py` lists
every sprite that shows lawn or yard, with the ground it stands on (`base`), painted **traces** (trodden paths, bare earth, beds, ruts, puddles)
and **props** (bench, woodpile, washing, well: `models/lots.py`). Coordinates are the tile's metres. `tools/sgfx/lots.py` puts three layers
together at 1x, 2x and 4x: the base ground's own pixels at the same screen spot, the traces (their colours are pixels of other
landscape grounds: bare land, concrete, desert), and the render with its shadow. The render is kept in `sprites/soviet/lots/`.

- **After repainting grass, tundra, steppe, desert, snow, bare land or concrete: `python tools/sgfx/lots.py`** (all lots, no Blender,
  10 s), then `icons.py`. `rebuild_all.sh` does it; `lots.py --check` and `stale_ground.py` say whether it is due.
- Changing a trace needs `lots.py ID`; changing a prop, a house or its shadow needs `detail_render.sh ID`.
- `flat=True`: a ground sprite of its own under the house. Such a house sprite draws no lawn, and at stages 1-2 the game shows bare land there.
  `flat=False`: the house sprite brings its whole plot, because the game puts the house on concrete, on bare land, or (snowy houses) on the summer ground.
- One sprite, one ground: houses that several climates build (1442, 1545, 1565, 4442) stand on concrete with trodden earth and beds, the large HQs
  (2618-2631) have planted beds. The tiny to medium HQ grounds and the farm grounds have climate copies (`src=` shares the render).
- In a model, `kit.LOT` is true while a lot renders: draw no lawn and no soil then. render.py adds a shadow catcher instead.
- finish.py treats pixels in which the ground shows as ground (no grade, the ground's 8bpp dither in step with the tiles around).

`tools/sgfx/palettize.py` takes a render, which is an RGBA image at 4x supersampling, and writes:
- `sprites/soviet/png/<id>.png`: the 8bpp DOS-palette sprite.
- `sprites/soviet/z1|z2|z4/<id>.png`: 32bpp at 1x, 2x and 4x, plus `<id>_m.png`, an 8bpp company-colour mask.
- `sprites/soviet/meta/<id>.json`: sizes and offsets. There is one file per sprite, so branches merge without conflicts.
- `sprites/soviet/soviet.pnml`: regenerated from all the meta files (`palettize.py --pnml`).

Climate-grf sprites use the ids `100000 + base` (sub-arctic) and `200000 + base` (sub-tropical). `climate_pnml.py`
writes them into `arctic.pnml` and `tropic.pnml`; its `MIRROR` table reuses a base sprite unchanged.
Extra-grf sprites use ids from 90000 up, and only their file names use that id. **Reserve a block for each area
before branches start** (table in section 2): two 1.2 branches both took 94000.

## 2. Where everything is (sprite id map)

| Area | Ids | Jobs | Models / generator |
|---|---|---|---|
| Town houses (temperate) | 1421–1575, 4405–4417 | jobs.py, jobs_town.py | models/bld.py, town.py |
| Plots, yards, building sites, lawns of all buildings | 1424–1574 (grounds), farm grounds 2106–2116, 2077, 2173, HQ 2603–2617, airfield 2636–2675 + climate copies (all in `lots_spec.py`) | lots_spec.py | models/lots.py, lots.py |
| Monuments, parks, company statue | 1454–1457, 2632 | jobs.py | models/monuments.py |
| Ground: grass, clear, rough, rocky, concrete | 3924–4041, 1420 | jobs_terrain.py | terrain_gen.py (painted) |
| Fields, field fences | 4126–4296, 4090–4125 | jobs_terrain.py | terrain_gen.py / models/terrain_fences.py |
| Trees (all sets), roadside tree | 1576–1946, 4626 | jobs_terrain.py, climates | models/terrain_trees.py, climate_trees.py |
| Roads, lights, road works | 1313–1350, 1406–1419 | jobs_infra.py | models/infra.py |
| Track, fences, crossings, depots | 1005–1036, 1301–1308, 1370–1377, 1063–1068, 1408–1413 | jobs_infra.py | models/infra_rail.py, infra_bld.py |
| Signals (base), stations, bay stops | 1275–1290, 1069–1086, 2692–2723 | jobs_infra.py | models/infra*.py, infra_station.py |
| Tunnels, bridges | 2365–2372, 2389–2396, 2437–2580 | jobs_infra.py | models/infra_tunnel.py, infra_bridge.py |
| Monorail, maglev: track, stations, depots, crossings, tunnels, bridges | 1087–1250, 1382–1405, 2373–2388, 2405–2420, 2581–2592, 4324–4403, extra 95000–95007 (all listed in qa/MONO_IDS.md) | jobs_mono.py | models/infra_mono.py |
| Industries (temperate) | 2011–2183, 2293–2340 | jobs_industry.py | models/industry_*.py |
| HQ, transmitter, lighthouse, airports, docks, ship depot | 2601–2691, 2727–2732, 4070–4075, extra 94000–94015 | jobs_industry.py | models/industry_objects.py, industry_airport.py |
| Road vehicles | 3092–3611 (8 directions each) | jobs_vehicles.py | models/veh.py, trucks.py, vparts.py |
| Trains, wagons | 2733–3016 | jobs_rail.py | models/rail.py, rail_loco.py, rail_future.py |
| Arctic / tropic lorries, wagons, locomotives | inside 2757–2904, 3017–3072, 3140–3667 (base grf, not climate copies) | climate_jobs_vehicles.py | models/climate_vehicles.py |
| Ships, aircraft (+ rotors) | 3669–3700, 3741–3904 | jobs_rail.py | models/ships.py, planes.py |
| Sea, shores, rivers, canals, sea rocks | 4061–4069 + extra 90000–90411 | jobs_water.py | water_gen.py (painted) |
| Catenary, extra signals, drive-through stops, one-way, waypoints, foundations | extra 91000–92089, base 990–1003 | jobs_extra.py | models/extra_*.py, extra_found.py |
| Trams, sloped track, locks, aqueducts | extra 93000–93407 | jobs_trams.py | models/trams*.py |
| Rail waypoint, snowy locks, disaster vehicles | extra 97000–97105, base 3905–3923 | jobs_small.py | models/extra_waypoint.py, trams_locks.py (snow=), disaster.py |
| Smoke, sparks, explosions | 3073–3089, 3701–3740 | jobs_industry.py | models/effects.py (painted) |
| Toolbar icons and cursors of buildings, bridge list, airport previews | about 60 base ids, extra 97120–97138 (list: `icons.py`) | – | icons.py: puts the current 4x sprites together and scales them. **Run it again after changing a depot, station, stop, bridge, tunnel, airport, dock, HQ, lighthouse or transmitter** (12 s, no Blender) |
| Shared helpers | | | roofs.py (slate, iron, felt, chimneys), site.py (building sites), industry_detail.py (fans, hoppers, cranes, railings), treeplace.py (trees and shrubs), infra_shade.py (side shading) |
| Sub-arctic / sub-tropical (houses, industries, terrain, climate copies) | 100000+ / 200000+, 4418–4625, 2161–2364 | jobs_climates.py, climate_jobs_*.py | models/climate_*.py, climate_terrain.py |

To find out what an OpenGFX sprite id is, read the comments in `sprites/base/*.pnml`, then OpenTTD's
`src/table/*.h` (16.0): `town_land.h` for houses, `sprites.h`, `track_land.h`, `road_land.h`,
`industry_land.h`, `engines.h`. `tools/sgfx/extra_sprites.py FILE` prints the extra-grf numbering.

## 3. Making a new theme: the fast route

1. **Rename the set first** (a new base set must not reuse SovietGFX's ids):
   - `Makefile.config`: `REPO_NAME`, `PROJECT_FILENAME`, the grf names, the shortname (4 characters) and the GRF ids.
     The extra grf's id is in `sgfxe_extra.pnml` (`"\FFSG\01"`).
   - The obg description, `lang/*`, `README.md`, `bananas.ini` and `bananas_description.txt`.
   - Keep `license.txt` (GPL v2) and the OpenGFX credits.
2. **Retune the three global knobs.** This alone changes the whole game's mood in an hour:
   - `scripts/nmlc_override.py`: the GRADE (`GRADE_SATURATION`, `GRADE_DARKEN`, `_lut()`). It is a palette
     remap of every remaining OpenGFX sprite. For cyberpunk you would map to dark, slightly blue-purple
     values. Keep the protected index ranges as they are (0–9, 198–205 company colour, 217–255 animated,
     80–87 on vehicles). `SGFX_NO_GRADE=1` builds without the grade.
   - `tools/sgfx/kit.py`: `grade()` (`SATURATION`, `DARKEN`, `FLAT_SATURATION`). It grades every material
     colour of the renders. Emissive materials and company colour are exempt, so neon signs stay bright.
   - `tools/sgfx/render.py`: the light. Sun energy and angle, sky colour and strength. For night and neon:
     weak cold sky, almost no sun, and emissive materials (`mat(..., emit=…)`) for signs and windows.
3. **Change materials before changing geometry.** Models take colours from `mat()` calls. Windows use
   `glz()` / `tex="glass"`, which varies per pane, and signs use `text()`, which handles any Unicode
   (Cyrillic, katakana…). A cyberpunk town is mostly the same blocks with dark glass, emissive signs,
   rooftop clutter, cables and holograms. Copy a model module, change its look, and point the jobs at it.
4. **Re-render everything:** `tools/sgfx/rebuild_all.sh`. It runs Blender jobs on GPU and CPU in parallel,
   then the painted generators, then composites, palettize, the pnml lists and the build.
   - At about 5 s per Blender sprite, a full run takes several hours; the painted parts take minutes.
   - While iterating, render one area: `rebuild_all.sh --only town`, `--only vehicles`, … (see `--help`).
5. **Then replace what must look different**, in this order: town houses (most visible), roads and
   ground, vehicles, industries, the rest.
6. **Parallel work with several Claude agents works well.** Give each area its own git worktree
   (`git worktree add ../X-area -b area master`), its own jobs module and its own model files.
   - After merging, rebuild the generated lists: `palettize.py --pnml` and `climate_pnml.py`.
     `soviet.pnml` conflicts are expected; regenerate it rather than resolving the conflict.
   - Never call Claude Code's `EnterWorktree` while agents run: it pins every agent's shell to that worktree.

### The build-time grade (finish.py): colour, lightness and 1x clarity without re-rendering

`tools/sgfx/finish.py` grades every one of our 32bpp sprites when it is built (`grade32`), at 1x, 2x and 4x, and makes
the 8bpp sprite from the graded 1x one. No committed sprite changes, and new sprites get it by themselves. It exists
because kit.py's grade halves the saturation of every material, and 1.2's darker roofs, dark window glass and
embedded trees left towns nearly without colour.

- **Families** (`family()`, from the job's model and kind): *build* (houses, monuments, industries, airport
  buildings), *tree* (landscape trees, forest industry), *vehicle*. Everything else is **not graded**: ground, roads, rail,
  water, foundations, fences, bridges, stations, depots, effects (smoke, flames), and yards and slabs inside the building models
  (`GROUND_KIND`, `_yard()`: sprites that are mostly their tile's ground; `YARDS` for exceptions). They must keep
  matching the tiles and overlays next to them. A new ground-like kind in a building module needs a name that
  `GROUND_KIND` matches (…_ground, …_yard, …_pit).
- **Strength** `GRADES` (OKLab): `mid` is what we ship. Lift = added to the lightness of the mid tones only (full between
  L 0.50 and 0.72, zero below 0.30 and above 0.90, so bitumen stays dark and whites do not clip). Gain = chroma boost,
  hue kept, full for chroma 0.03 to 0.05, zero below 0.012 (concrete, asphalt) and above 0.10 (signs, flags, lamps).

  | strength | buildings: lift, gain | trees: lift, gain |
  |---|---|---|
  | soft | 0.020, +25 % | 0.012, 0 |
  | **mid** | 0.035, +45 % | 0.022, +5 % |
  | full | 0.050, +75 % | 0.030, +12 % |

- **Never touched:** pixels with a mask (company colour, animated water and lights) and magenta. In buildings also leaves and
  lawns, and the grade fades out over the last 14 px above the tile's lower edge, so paving and lawn in a
  building sprite still join the ground sprite.
- **Clarity** `CLARITY` (1x 0.45, 2x 0.25, 4x none), buildings and vehicles: sharpens lightness only where neighbours differ
  by more than `CLARITY_CORE`, and never beyond the lightest / darkest neighbour. So edges, windows and roof lines get
  crisper without halos, and fine texture is not amplified.
- **8bpp** of buildings and vehicles (`quantise_flat`): the surface's colour is averaged first (`smooth_ab`), so a wall is tinted or
  grey as a whole; then hue counts more than chroma. Brick stays red, green roofs green, concrete true grey; pale mint,
  chocolate and rust stay grey because the palette only has loud greens and oranges there. `TINTED` holds the limits per hue. No dither.
- **Comparing:** `SGFX_GRADE=off|soft|mid|full` and `SGFX_CLARITY=0` build variants (the NML cache notices). Judge in game at
  1x next to the last release and OpenGFX: at `full`, red tin roofs and blue seats start to look like toys.
- The grade cannot add colour that a model does not have, and it leaves dark roofs alone. Those belong in the models:
  - **Flat roofs** come in four kinds, `ROOF_PAL` in models/bld.py: bitumen (fresh, near black), ruberoid (weathered grey), gravel, aluminium
    (painted felt). `ROOF_OF` picks one per building, the same for all its tiles; a new flat-roofed house needs an entry, or it
    gets bitumen. Weathered roofs keep one or two fresh black patches.
  - **Accents** are spread over many buildings: pastel plaster on older houses, painted balcony screens and spandrels on panel blocks,
    terracotta tiles and a red sign on the univermag. No single loud building: a common house repeats all over a city.
  - `glz()` in bld.py sets how many panes are curtained, sky-lit or lit (about one in seven).
  - `mat()` halves the saturation (kit.grade), so give an accent about twice the saturation you want to see.

## 4. Rules that keep sprites lining up

- **Camera:** orthographic at (60°, 0, 135°), tile = 16 × 16 m; one tile side = 45.25 px at 1x, rendered at 4x.
  - The world origin is the tile's north corner (the top vertex of the diamond).
  - Only the +X face (lower left), the +Y face (lower right) and the tops are visible: put the detail there.
- **Ground tiles:** OpenGFX's exact 64 × 31 diamond at offset (−31, 0), with the same outline on every one
  of the 19 slope shapes. Painted generators copy OpenGFX's outlines pixel for pixel. Ground jobs rendered
  in Blender need `alpha=200`.
- **House table:** each house sprite has a dx/dy offset and a bounding box in `town_land.h`. Shift the model
  to match (for example `stalin_spire(ox=…)`). Multi-tile buildings are cut into tile parts with
  `part=(px, py)` (see models/town.py).
- **Vehicles:** build them driving towards +X, centred on the origin.
  - The jobs give `dir` 0–7 (N, NE, E, SE, S, SW, W, NW) and `scale`.
  - Trains are 8 m long and stretched by √2 on the diagonal views.
  - Per-direction shifts must match OpenGFX's, or wagons float above the rails (see jobs_rail.py, shipshift.py).
- **Company colour:** paint the part magenta (#a800a8 / #ff00ff) AND set `cc=True` on the job. Without the
  flag the magenta stays raw in 32bpp; the scan in section 5 catches it. Only for things a company owns (vehicles, HQ,
  stations, airports, docks, depots): industries have no owner, so OpenTTD paints their mask in a random bright colour.
- **Water:** water pixels must keep OpenGFX's animated palette indices (217–223); 32bpp water carries an
  8bpp mask with those indices (water_gen.py). An animated pixel can only change the *brightness* of OpenTTD's navy,
  never its hue.
  - Every water pixel animates. Mixing in still, grey pixels to get another water colour read as noise at 4x and in canals;
    the code is still there for experiments (`STILL_WATER=1`). The lighter shore band is a soft brightness lift
    (`SHALLOW_LIFT`).
  - Sprites that hold water have their own zoomed-out levels (section 8, "Water and zoom levels").
  - palettize.py writes an aqueduct's meta without them: run trams_water.py after it. Never run `water_restyle.py` on aqueducts.
- **Snow on sub-arctic industries:** one rule, set by where the game founds each industry
  (`climate_industry_common.old_snow`).
  - Forest: always above the snow line, so deep in snow.
  - Farm: always below the snow line, so no snow at all, buildings or grounds.
  - Gold mine, paper mill, printing works and the arctic copy of the oil wells: either side of the line with one
    set of sprites, so a thin old dusting in patches on roofs, over bare yards. Never closed white sheets.
  - Sprites shared with the other climates (coal mine, power station, food plant...): bare.
- **Faces in one plane render pure black.** Where two boxes overlap and share a face plane (parapet corners, coping lines, a sign on
  a wall, two decals in one place), each hides the light from the other in Cycles. `decoplanar()` in models/industry.py moves
  such faces 0.2 mm apart at the end of a build. Industry models call it themselves; any other builder gets it with the decorator
  `@site.apart` on its `build()`. Use it in new model modules.
  Check with `black_scan.py` after rendering (`--all` for every sprite). Tunnel mouths and steam locomotives are meant to be dark.
- **Cutting a model at a tile edge:** `town._clip()` closes the cut with a face. On foliage made of thousands of leaf cards that gives
  big black polygons, so leaf materials and objects carry `open_cut` and are cut but never closed. Set it on new foliage.
- **Thin details at 1x:** wires and cables come out 2–3 px wide in 8bpp. Accept that, or draw them as single pixels.

## 5. Checking your work

| Tool | Shows |
|---|---|
| `sheet.py OUT.png IDS [--ours]` | OpenGFX's sprite next to ours; the red dot is the origin |
| `vehsheet.py`, `vehz4.py`, `railsheet.py` | vehicles in all 8 directions, at 1x and 4x |
| `townsheet.py`, `indsheet.py`, `infrasheet.py`, `extrasheet.py`, `climate_sheet.py` | area sheets, including multi-tile layouts |
| `ingame.sh BUNDLE SovietGFX OUT.png YEAR SEED [TILE]` | a real OpenTTD 16 game, offscreen and silent: giant 8bpp shot, or a 4x 32bpp shot of TILE |
| `ingame_ind.sh`, `infra_ingame.sh`, `extra_ingame.sh`, `railgame.sh`, `ingame_climate.sh` | the same, with a test AI or game script that builds every industry, a rail/road yard, catenary and signals, trains and ships, or another climate |
| `ind_aptgame.sh`, `ind_dockgame.sh`, `climveh_ingame.sh`, `trams_ingame.sh`, `junction_ingame.sh`, `signal_ingame.sh` | the same for all airport types, docks, arctic / tropic vehicles, trams and canals, all junctions, signals on either side |
| `monogame.sh`, `mono_shot.sh`, `mono_portals.sh` | monorail and maglev: a test yard, shots from a savegame, tunnel portals per climate |
| `track_check.py`, `mono_check.py` | all 63 flat track combinations: covered rail or beam pixels, bits of track that isn't there (both must be 0 for monorail / maglev) |
| `flicker_ingame.sh`, `ind_flicker.sh`, `mono_flicker.sh` + `flicker_diff.py` | partial against full redraw (section 8) |
| `overhang_audit.py`, `bbox_audit.py`, `alpha_audit.py`, `canvas_audit.py` | pixels outside OpenGFX's sprite or the bounding box; sprites cut off by the render canvas |
| `redraw_scan.py` | house, industry and object sprites wider than the area the game redraws when their tile changes (section 8); must be 0 |
| `bridge_joints.py --check` | pixels a bridge joint has in two sprites, which flicker (must be 0; the bridge build scripts clear them) |
| `black_scan.py` | near-black pixels: faces in one plane, closed cuts (section 4) |
| `depth_table.py`, `depth_compare.py` | how far 8bpp is from 32bpp, per sprite group or for two shots of one view |
| `tree_embed_scan.py` | which sprites contain landscape trees and must be re-rendered when the trees change |
| `towntile.py GIANT.png 128` | the biggest town's tile, for the TILE argument (snow fools it: pick by eye) |

Always check in game, and best from a check savegame (section 0.2): the same tiles in the last release, the new build and OpenGFX.
Sheets cannot show seams, wrong offsets or palette problems.

Find raw magenta (a missing `cc=True`):

```
python3 - <<'E'
import glob,numpy as np; from PIL import Image
for f in glob.glob('sprites/soviet/z4/*[0-9].png'):
    a=np.asarray(Image.open(f).convert('RGBA')).astype(int)
    if (((a[...,3]>128)&(a[...,1]<60)&(a[...,0]>150)&(a[...,2]>150)).sum()>20): print(f)
E
```

## 6. Build and test traps (save yourself the hours)

**Building**
- **PATH:** `make` calls `python3`, NML and `grfid`. Put `.venv/bin` and `~/.local/bin` first on PATH for every build, also in
  background jobs and in a fresh clone (it has no `.venv` of its own).
- **Did it really build?** A build in the background, or one piped into `grep` or `tail` (the last step of `rebuild_all.sh` is), returns the exit
  code of the wrong command. Check that the grf files are new, use `set -o pipefail`, and read the log.
- **Untracked sprite files:** new ids make new files in `sprites/soviet/{png,z1,z2,z4,meta}`. If they aren't committed, the build works for
  you and for nobody else. Before calling a branch done: `git status --short sprites/`, then build a clean clone.
- **NML cache:** NML caches by file time only. nmlc_override clears `.nmlcache` by itself when `finish.VERSION`
  or the GRADE constants change (`.nmlcache/sgfx_stamp.txt`): bump `VERSION` after changing finish.py (the grfs depend on that file, so `make` rebuilds them). `make -j` starts several
  compilers at once, and they raced on that stamp; it is now written to a temporary file and renamed. Do the same for
  anything else the wrapper writes.
- **GIMP:** if `gimp-console` is installed, OpenGFX's Makefile regenerates its `*.gimp.png` sources and breaks
  them. `Makefile.config` sets `GIMP :=` to prevent this. Leave it.
- **Build tools:** the `.obg` step needs `grfid` from grfcodec. Without root: `apt-get download grfcodec`, then
  `dpkg-deb -x`, then copy into `~/.local/bin`. NML must be 0.9 or newer; it is in `.venv`.
- **Deleted files:** after deleting generated PNGs, delete `*.grf.dep` / `*.nml.dep`, or make fails on the missing files. When `_m.png`
  files appear or disappear, delete the stale `sgfx*.grf` / `sgfx*.nml`, or make keeps the old grfs.
- **`.gitignore`:** a pattern such as `png/99*.png` (meant for test ids) silently hid the foundations 990–999.
- **Blender:** Debian's build has no GPU support. Use blender.org's build with `SGFX_GPU=OPTIX`. Per-sprite setup
  dominates the time, so run a GPU process and a CPU process on halves of the job list rather than relying on the GPU alone.
- **State between jobs:** render.py builds many jobs in one Blender process. A module global that one model sets
  (lumpy loads for lorries) leaks into the next job, so the result depends on render order. Reset it after the job.
- **Disk space:** render into `qa/` inside the repo, not `/tmp`, which may be a small tmpfs.

**Testing**
- **Test the build you just made.** `make bundle` makes a `sovietgfx-<version>/` folder and leaves older ones next to it. Delete them all first
  (`rm -rf sovietgfx-*/`), and compare `md5sum sgfx1_base.grf` with the bundle's copy. When you test in your own game, move any
  copy downloaded through Online Content (`content_download/baseset/`) out of the way: both can carry the same version.
- **Stopping OpenTTD:** the offscreen game ignores SIGTERM. Use `kill -9` on the process you started, or `timeout -s KILL`, or old games pile up.
- **Map seed:** OpenTTD ignores `generation_seed` in the config. Use `-G SEED`; ingame.sh does.
- **Screenshot timing:**
  - `scrollto` only moves the view on the next frame, so ingame.sh scrolls at start and takes the shot a game month later.
  - `quit` in a script ends the game before the screenshot is written, so the harness polls for the file instead.
  - The null video driver cannot take screenshots: use `SDL_VIDEODRIVER=offscreen -v sdl`.
- **Zoom:** `zoom_min` / `zoom_max` alone don't zoom the view; `zoomto` does. Two flicker tools took 1x pictures labelled 4x.

**Shared sprites and shared code**
- **One sprite, several objects.** Look up every use of an id before giving it a meaning. 2095 is the refinery office *and* the airport office, so "Oil
  for the Motherland" hung on every airport; its sign must suit both. 2634 is the airport concrete and the road depot
  yard. The empty steel wagon is also the empty paper wagon. Check `jobs.JOBS` for duplicate ids after every merge.
- **Shared helpers change other areas silently.** `bld.crane`, `town._clip`, `treeplace` or a window material are used by towns, industries and
  climates alike. Nothing changes until somebody re-renders, and then sprites change that nobody is looking at. After changing a
  helper, find its users, re-render them in the same round, and look at them.
- **Ground is baked into other sprites.** Roads, track, crossings, tunnels, house plots and airport lawns contain a copy of the ground tile. After repainting a ground, composite
  them again (`infra_post.py` through `infra_build.sh`, `mono_build.sh`, `grass_half.py`, and `lots.py` for every plot and lawn), or the old ground shows as a strip
  along every line. 1.2's new snow needed this twice. Only *full* snow (4550-4568) is baked into track, roads, crossings and tunnel
  portals; the game draws those as fully snowed at any density. Quarter, half and three-quarter snow are baked into the river banks only
  (`climate_water.py river_snowquarter river_snowhalf river_snowthree`).
  A change of `slope_light()` also shades roads, track and plates on slopes (`infra_post.slope_shade`), shores and banks.
  Prove that nothing is left: `stale_ground.py REV` compares every baked copy with today's ground at 1x, 2x and 4x, and `stale_ground.py --find REV`
  looks through *all* sprites for pixels of the grounds as they were in commit REV.
- **Tunnel portals show the ground sprites themselves.** `infra_tunnel.surface()` maps the painted ground sprite (3981, 4550 and the climate copies, plus the slope)
  onto the hillside, the cutting floor and the mound. After repainting a ground, *render* the portals of that climate again; compositing is not enough.
  `stale_ground.py` doesn't notice a stale portal *hood* (the sprites with even ids, which hold no whole ground tile): 1.2 nearly shipped with old
  grass on them. So always render all portal sprites, monorail and maglev included. On portals 2421, 202393 and 202395 it raises a false alarm.
- **Order after repainting a ground:** roads, track and crossings, tunnel portals with their hoods, shores, plots (`lots.py`), icons, then the scans.
  Look at the ground on a large flat area at 1x before all of that: grids, blobs and wrong brightness only show there, and the rest takes an hour.
- **Thin snow must stay dark.** The ground gets its quarter and half snow one level below the snow line, but the game keeps roads, track, plots and
  houses there free of snow. In white half snow they look like dark islands. Brightness at 1x: tundra 93, quarter 124, half 170, three quarters 220, full 226.
  Soft edges, too: crisp little snow patches looked like gravel. (Industries have one sprite for all heights; ours are always snowy.)
- **Foundations are drawn after their flat neighbours,** so their ground covers whatever sticks up across the shared edge, such as a raised beam.
  Straight track on slopes therefore runs on a little past its tile (`PAST` in `infra_mono.py`). Don't do that for flat, curved or junction
  pieces: the ends stick out as spikes where the next piece turns off.
- **Bridge colours come from the game.** OpenTTD draws bridge types 3, 5, 7, 8, 11 and 12 with the recolour sprites 796-801 (`sprites/base/base-0775-recolor.pnml`), which
  remap 0x46-0x4F. Bridge jobs with `paint=True` render their steel magenta; palettize.py puts it on that ramp (32bpp: a mask with 0x4A and the light as brightness).
  Unmapped it is red oxide (types 4, 6, 10); CONCRETE is grey (3, 12), YELLOW our weathered green (5, 11), BROWN brown (7), RED ochre (8). Town houses use the same
  recolours, and so do the bridge pictures in the build menu. finish.py keeps every other bridge pixel off the ramp (`OFF_PAINT`).
- **Suspension bridge pieces.** Pylons stand where the engine puts the pillars: at the south end of A and D, the north end of B and C, both ends of E. The cable is at the deck
  between C and D, because lengths 7, 11, 15 ... put the plain concrete deck there.
- **Climate grfs** replace base sprites again in sub-arctic and sub-tropical. A temperate-only fix does not
  show there until it gets a climate copy or a MIRROR entry. The other way round, OpenGFX's extra files can hide ours:
  its arctic and tropic wagon files did.
- **Statue slot:** `1454` is built many times per town. Unique landmarks belong in the church slot
  (1434–1436, once per town) or the stadium slot.

**Ground and 8bpp**
- **8bpp = 32bpp:** what a player sees in 8bpp is finish.py's quantisation of the z1 sprite, not palettize's png/
  (sheets show the raw file; `finish.py OUTDIR IDS` writes the finished ones). Measure with `depth_compare.py`
  on the same view in both blitters and `depth_table.py` on the sprite files. `SGFX_NO_FINISH=1` builds without it.
  The teal palette ramp turns foliage turquoise, so finish.py's foliage class leaves it out.
- **Ground outlines at 4x:** ground tiles copy OpenGFX's 1x outline, which blown up is an 8 x 4 px staircase
  wherever two different grounds meet. finish.py fills the stair notches at 2x/4x (outline only grows, so no
  gaps). Unreplaced OpenGFX grounds that are copies of one we replaced (the paved plot of the palace, cinema,
  offices) get our sprite automatically (`palettize.ground_aliases`). Overlays cut by a tile outline (track
  and tram overlays, junction pieces) get the same notches filled from their uncut render
  (`infra_post.fill_notches`, run by `infra_post.py --zooms`). Only ever add pixels: smoothing the foundations by removing some made them flicker.
- **Ground that covers the map:** a tile sprite repeats, so any blob with an outline (snow patch, dome, haystack) turns into
  a pattern. Judge a 20 x 20 field at 1x first, then hills. The opposite fails too: detail finer than a 1x pixel
  averages out, and white crumbs on olive came out as concrete grey; sharp or bold patches turned into camouflage, and a closed grey
  three-quarter cover drew a hard band round every hilltop. What works (climate_terrain.py): closed,
  clean bluish-white drifts of a quarter to an eighth of a tile with warm straw tips standing out of them, so that the two differ in hue and
  the mean is a warm white, not grey (`SNOW_LOOK`); slow waves held to a budget, least for those that line up from tile to tile (`calm_waves`, `SNOW_BUDGET`); and a snow cover that follows the *height* on slopes
  (`terrain_gen.HEIGHT_LEVELS`): the foot of a slope has its own density, its top edge the next one, as the tiles above have, so the snow line has no
  edges above the first quarter. River banks take the same mix (`water_gen.land_at`).
  On the sunlit side of snow the crest and toe lines of slopes drew a white lattice of tile outlines: `terrain_gen.CAP_CREASE` weakens them there.
- **Boulders on rocky tundra** are terrain_rough's, darker and with snow on their backs (`climate_terrain.boulder_layer`). The overlays for rocks
  under snow (`climate_water.py landrocks`) come from the same function: change both together. Many small stones with white tops read as litter at 1x.
  Regrowing land (bare1, bare2 and the climate copies) uses the same method (`terrain_gen.even_field`, `REGROW`): the stages differ in their mean
  colour, the patches have soft edges and never show pure soil or pure grass.
- **How the full grass is made:** `terrain_meadow.py` paints tufts and undergrowth blade by blade on the screen's 1x pixel lattice (so a stroke
  survives the shrink to 1x), then `terrain_grass.py` lowers the contrast a little (`CALM`) and sets the slow waves to `GRASS_BUDGET`. What gives the
  tile grid away is the few longest waves, not detail: waves of 1 to 2 per tile and those along the tile's directions get almost nothing. Hue may
  drift far less than lightness, or the meadow gets rusty and teal patches. Tufts in loose groups on open turf were tried and dropped: one gap
  per tile, and the eye finds it on every tile. Judge a ground on a large flat area at 1x first, then at 4x, never on a single tile.
- **After merging ground branches,** repaint everything and compare with the committed sprites: it must be pixel-identical. That is how we
  noticed two branches that each defined their own `even_points` and `ROUGH` in `climate_terrain.py`; git had merged them without a conflict.
- **Lines from nowhere:** a repeated tile also repeats every chance row of plants: along the tile edges and straight up, down or across the screen such a
  row runs on through the whole map as a line. `climate_terrain.even_light` takes out those rows and all waves longer than a quarter tile.
- **Rough and rocky land** (`terrain_rough.py`) is `grass()` plus single plants, stones and a log drawn at their height; each keeps clear of the tile edge by its
  own size (`fits`). After changing `grass()`, repaint them (`terrain_gen.py rough0 rough1 rough2 rough3 rough4 rocks rocksb`). OpenTTD draws 4000, 4019 and 4020 twice
  as often as 4021 and 4022. Rocky land alternates with a second set (4042-4060), switched on in `extra-rocks.pnml` for the temperate climate only. A landscape NewGRF
  that replaces 4023-4041 but not 4042-4060 would get half of our rocks between its own: add its id to the list in that file.
- **Slope light:** lit slopes are capped per material (terrain_gen.LIT_CAP; for pavement and asphalt infra_post.LIT_CAP_*), and the shade has a
  soft floor (`shade_floor`): the steepest slope keeps about 0.68 of the flat tile's screen brightness, the others lie in order above it
  (0.75, 0.80, 0.90), so hills read without black wedges. `infra_tunnel._light` repeats the formula, because Blender's Python can't import it.
- **8bpp of ground** (`finish._solve_ground`): the hue is fixed first (only palette entries near the colour's own hue, no blue-greys), then a regular
  4 x 4 dither of two entries, usually one tinted and one grey of the same lightness, meets lightness and chroma. Nearest colour alone turned tundra
  mustard, ploughed soil slate and green fields teal. Water edges use it too, and the untouched ground round roads and track gets exactly the
  tile's own indices (`on_ground`).

## 7. Releasing on BaNaNaS (the in-game content list)

1. Declare the set 32bpp: `REPO_BLITTER = 32bpp` in Makefile.config, or OpenTTD may pick the 8bpp blitter
   and nobody sees the 32bpp/4x sprites.
2. GPL needs the source available: make the repo public before publishing.
3. Tag the release (`git tag -a 1.0`); the build takes its version from the tag. Then `make bundle_tar`.
   - The set's internal version (obg `version`) is the commit date in days since 2000, and OpenTTD uses it to pick the newer
     of two installed copies. A second release on the same day needs a bumped number: `make bundle_tar NEWGRF_VERSION=<previous + 1>`.
4. Test the tar in a fresh game, and on a vanilla server: a local dedicated server with OpenGFX and
   a client with your set (`-n 127.0.0.1:PORT`) must join without NewGRF mismatches.
   - Test builds need a higher number than the last release, and the release then hides behind them: remove them from the baseset folder.
   - Before pushing: no test pictures in git (`git ls-files qa` must be empty), and search the diff for private data.
5. BaNaNaS rejects `license.txt` when the licence is GPL v2: remove it from the tar before uploading
   (`tar xf X.tar && rm X/license.txt && tar cf X-bananas.tar X`). The description may be at most 511 characters.
6. Upload on https://bananas.openttd.org/manager in ONE tab: each "Upload new content" click starts a new
   session and throws away the previous upload. For a new version use "Upload update" on the package page. Order: terms box, upload the tar with "Add",
   "Auto-fill", check the fields (project site, GPL v2, Vanilla OpenTTD minimum `>= 14.0`, JGRPP empty), Validate, Publish.
   Browser automation can't hand over files above 10 MB, so a person uploads the file.

## 8. Bugs that only show in a running game, and the rules that prevent them

Players found most of these after 1.0. They all looked fine on sprite sheets and in still screenshots.

**Flicker when vehicles pass ("only when a train/bus/plane is near").** When something moves, OpenTTD redraws
only a small rectangle and draws the sprites that touch it. Two rules keep partial and full redraws identical:
- A parent sprite's rectangle must cover its child sprites. OpenTTD drops a parent's children (track on
  foundations, glass on station roofs) when the parent's rect misses the dirty area. Sprites that other
  sprites stand on keep OpenGFX's full rect: job flags `NOCROP` and `rect=`.
- A sprite must not draw outside its bounding box where OpenTTD doesn't sort it against neighbours
  (station roofs, bridge decks, trusses and pylons that overhang the tile). Keep every part inside its tile.
  Ground sprites aren't sorted at all: a bulldozer on a waste heap that stuck out 8 px above its diamond flickered.
- Children placed relative to the parent's top-left corner (station glass, switchyard sparks, the house lift)
  move when the parent is cropped differently: palettize `unify=True` / `child_of=`.
- Test: `tools/sgfx/flicker_ingame.sh` takes `screenshot viewport` (built from partial redraws) and
  `screenshot normal` (full render) in the same tick, with trains, buses and planes moving.
  `flicker_diff.py` must report 0 differing pixels, as OpenGFX does. ZOOM 0 / 1 really zooms the view
  (`zoomto`) and compares it with `screenshot big`. Its scene has no town houses: for those, use a town with buses. A few differences
  come from trees that have just grown; look at each one before you call it that.
- **A slice of the old sprite stays behind when a house changes stage.** A changed tile redraws only its own 64 columns, 200 px up and 48 px down
  (at 1x, `MarkTileDirtyByTile`). Trees, crane jibs and fences must not stick out sideways: `render.py` slides plants inwards
  (`treeplace.keep_in_tile`), `palettize.py` cuts the soft edge and warns above 1 px, and `redraw_scan.py` checks every such sprite.
- Bridge joints: the engine can't sort a front girder against the southern ramp or the next far girder. The overlap that closes the
  seams flickered there, so `bridge_joints.py` gives every shared pixel to one sprite.
- A ground sprite is drawn before all buildings: whatever stands on it must stay inside its own diamond on screen (an HQ flag was cut off by the wing).
- Audits: `overhang_audit.py`, `bbox_audit.py` and `alpha_audit.py` compare every sprite with OpenGFX's.
- Engine quirks such as vehicles clipping through a bridge deck happen with OpenGFX too. Only fix what is
  worse than OpenGFX in the same scene.

**Vehicles in the wrong lane.** A vehicle's lane comes from its game position, but where it appears comes
from the sprite's offsets. Rotating a model around the origin is not enough. Measure every vehicle sprite
against OpenGFX's per direction (horizontal centre and bottom edge): `tools/sgfx/roadshift.py --write` writes
`veh_shift.json`, jobs pass it as `wshift`, and render.py applies it. Trains and ships have the same
correction (jobs_rail.py, shipshift.py). Re-measure after re-rendering: every direction should be within
0.5 px. The measure follows the outline, so a new hull shape can move it although the ship is centred: look before you write
the result back with `--write`.

**Level crossings.** Build the crossing's rails from the plain track's own geometry, not a copy. A copy drifts
(ours sat 0.5 m low), and in the isometric view a height error looks like a sideways shift.

**Smoke not coming out of the chimney.** Industry smoke and sparks spawn at positions fixed in OpenTTD's code
(industry_cmd.cpp): the power station plume at tile (15, 14) and 59 px up, the copper mine puff at (6, 6)
and 43 px up. Either put the chimney there or start the smoke sprite at your chimney (the plume sprites'
own offsets). Smoke sprites shared with crash smoke can't move, so move the model instead.

**Things that look cheap at 4x.**
- Ball-and-stick trees inside building models: use `models/treeplace.py`, which plants the landscape's own trees.
- Toy-box vehicles on industry tiles: build them from `trucks.py` / `vparts.py` parts (`models/industry_vehicles.py`).
- Deep pits cut into tiles: OpenTTD crops a ground sprite 16 px below its diamond, so model a pit as one
  continuous terrain mesh and show each tile only through its own diamond (`models/industry_pit.py`).
- A slot that towns build often (the statue slot 1454, parks) must not hold a unique landmark.

**Signals (found in 1.0).** OpenTTD's signal slots are named by the direction of the train they protect
(OpenGFX's `tmpl_signals` comments: "ne-sw", "sw-ne", ...). For every slot the lamps must face that approaching
train, exactly like OpenGFX's sprite for that slot. Our two Y-axis slots were mirrored, so players read the
travel direction backwards. Check every slot side by side with OpenGFX in game (`signal_ingame.sh`,
`signal_sheet.py`). Different signal types (path vs one-way path) must be distinguishable at a glance.
Which side of the track they stand on is the player's setting, not the set's (section 12).

**Junctions.** A rail tile is one combined ground sprite plus rails-only overlays drawn on top. An overlay must
never draw sleepers over a rail of a track drawn earlier: move those sleeper pixels into the junction ground
sprites. `track_sheet.py` / `track_check.py` check all 63 flat combinations (0 covered rail pixels).
A junction ground is shared by many combinations, so whatever it holds of a piece also shows where that piece
isn't built. For raised track (monorail, maglev) keep it empty and shape the beam so the overlays need no
help: thin where pieces meet or cross, deep only over the piers (`infra_mono.haunch`, `mono_check.py`).

**Bridges and crossings** use the plain track's exact geometry (`ballast()`, `sleepers_rails()`), never a copy.
Bridge heads continue the track past the tile edge.

**Water and zoom levels.** OpenTTD makes zoomed-out views by point-sampling the 1x sprite, so per-pixel detail
sparkles there. Give water sprites explicit out-2x/4x/8x levels (palettize `OUT_ZOOMS`, `water_zoomout.py`)
with the detailed pattern point-sampled from 1x: animated at out 2x, frozen at out 4x / 8x (palette
animation frame 0 baked into RGB, no mask; 8bpp: nearest non-animated colour), so the far view does not move. Only sprites that contain water get
out levels; giving them to land overlays (banks, dikes, rocks) produced a dotted blue line along river banks.
Water pixels all animate up close (section 4).

## 9. What was never verified (1.2): check these yourself

**Never seen in a running game, or not named in any review**
- Monorail and maglev level crossings with closed barriers, and in towns (sheets only).
- Sloped track sprites (OpenTTD only shows them as path reservations); tram tracks on crossings with catenary; the semaphore signals.
- Arctic forest industry close up; the construction stages of the lumber mill; a loaded steel wagon or lorry; livestock vans in the arctic; grain and
  wood on the monorail.
- River rapids up close; the bridge types the test AI doesn't build (5, 8, 10 and up).
- Diesel exhaust and pantograph sparks (never caught in a screenshot); switchyard sparks (offline composite only).
- Other blitters: OpenGL alignment, and 40bpp-anim (it crashes offscreen, also with OpenGFX).
- JGRPP; multiplayer only on a local vanilla dedicated server, never with many players.
- The rebuilds after the second critic round (snow and rocks, printing works, gold mine, small HQ, Univermag, station roofs, building
  sites, tubular bridge, ships) were checked by their authors; there is no independent review report for them yet.

- Flicker in arctic and tropic towns and beside monorail track (temperate city: 0 pixels); canals and trams in arctic and tropic on the new ground;
  portals and airports in 8bpp.

**Known small flaws**
- Maglev: faint lane stubs on beams where another piece could cross but isn't built (MONO_DESIGN.md section 2).
- Faint sleeper bits on some junction tiles where neither of the overlapping tracks is built. Monorail and maglev have none, but
  a hair-thin gap in the beam instead (docs/design/MONO_DESIGN.md).
- Airport fences flicker at 4x: single pixels at tile corners. A bridge pylon against a house roof does the same.
- The foot of a catenary pylon on a sloped bridge head flickers at 4x while a train passes (OpenGFX's does too: the engine sorts it either way).
- River rapids lose their foam at 4x zoomed out; at 8x out the sea shows a faint repeating pattern (old water and OpenGFX do too).
- 8bpp blitter only: thin poles vanish at the alpha cut.
- Some original engines have no OpenGFX slot for a Soviet counterpart (TEM2, VL8, VL80, ChS2).
- Toyland and the smoke/spark of toyland industries are OpenGFX's (graded).

Open work is in docs/BACKLOG.md.

## 10. Working with several agents (how we lost time, so you don't)

- **Never use Claude Code's `EnterWorktree` while agents run:** it pins their shells. Make worktrees with `git worktree add`. Copy an agent's `qa/` pictures
  out before removing its worktree, or the proof is gone.
- **Hand out ids first.** Give each branch its own block of extra-grf ids and its own jobs module. Two branches both used 94000–94007, and one had to be
  renumbered after the fact.
- **Agree on shared code.** One branch owns a helper at a time. When another branch needs it, merge first (section 6, "Shared helpers").
- **Test scripts lie.** One "all airports" test had built no airport: every command had failed, and its pictures showed bare grass. A flicker test
  blocked its own trains. Log every failed command, and look at the picture: is the thing in it?
- **Reports lie too, in good faith.** "A few pixels", "all types", "nothing else changed" were each wrong once. Ask for the number and the picture, and
  let the reviewer measure again.
- **Estimates:** an agent doing one area took about 1-2.5 hours; a full re-render of ~4000 sprites about 2-3 hours.
- **Players find what sheets can't.** Go through section 8 and the skill's checklist in a real game before every release.

## 11. Design rules (from the feedback on 1.0 to 1.2)

**1x first.** Most people play at 1x. A sprite must be recognisable there before any detail at 4x counts: one clear shape, a few areas of clearly
different brightness, and no texture finer than a pixel.

- **No bare geometry.** Every box, cylinder and cone needs something that says what it is: a door, a ladder, a pipe, a railing, vents, a sign. A plain grey box
  on a roof reads as a mistake; with a door and louvres it is a machine room (`industry_detail.py` has such parts).
- **Roofs by real material.** Flat roofs: a mix of weathered grey felt, gravel, dull aluminium paint and only some fresh black bitumen (`ROOF_OF`). Pitched roofs: grey slate, or iron painted red-brown or green.
  Not one colour for all (docs/design/ROOF_RESEARCH.md).
- **Loose material is matte and broken.** Coal, ore and rubble heaps come from `industry_coal.loose_heap()` / `stockpile()`: tipped loads at the angle of repose
  (37 degrees), a crumbly surface, angular pieces that get bigger towards the foot, dust on the yard, no sheen. Any gloss, metre-wide facet or ball makes coal look like plastic.
- **No sphere trees or bushes,** anywhere. Use leaf cards from `treeplace.py`, uneven shapes, and a colour per species.
- **Ground that repeats on every tile** (snow, grass, dirt, fields) needs low contrast and no recognisable motif. Any shape the eye can pick out becomes wallpaper.
- **Station roofs must show the train.** The next platform's roof hides everything below a line that rises with its height, so keep roofs low, edge beams
  slim, and the side towards the viewer glazed. Judge it with a train under the roof, on both axes.
- **One street tree per climate.** The game has a single roadside tree sprite, with and without snow around it: no snow on the arctic one.
- **It must be obvious which track is connected.** No ballast, shadow or beam where no track is built, and clean ends. Test with
  the connection patch and a blind test (section 0).
- **Future transport looks as if the Soviet Union had built it:** precast concrete beams on piers, brutalist stations, steel, tiles and mosaics, not glossy
  science fiction. Railway, monorail and maglev must be told apart at a glance (docs/design/MONO_DESIGN.md).
- **Yards show people, not a colour.** The lawn is the landscape's; what makes it a yard is a path to the door, bare earth where one walks, a bed, a
  woodpile, a bench. Few things, different for each house type, soft edges (section 1, "Lots").
- **Slopes must read.** The player has to see hills at 1x, as in OpenGFX, but as soft shading, without hard bands or burnt-out white.
- **Signs say something real,** in correct Russian, and rarely the same thing twice in view. Empty boards and random mosaics look cheap at once.
- **Signal boards belong on one side.** A one-way path signal's no-entry board faces only the trains coming from behind; from the front one sees its bare
  back plate, square on the mast. Compare every direction with OpenGFX.
- **Tall industry needs structure up to the top.** The steel mill was sent back for plain one-coloured shapes, mostly on the roofs. Platforms, railings, pipes,
  hoists and bands fixed it; judge the top third of a building first, that is what players see.
- **Painted lines need a calm ground.** The meadow grass broke up the stadium's white lines at 1x; the pitch has its own mown turf now (`turf` in `lots.py`).
- **Common buildings must bear repetition.** A house type that fills cities can't be a landmark or carry a hotel's name.
- **One scale.** Storey heights are constants (`FH*` in models/bld.py), all aircraft share one scale, and so do machines and buildings on one tile.
- **Even quality.** One weak sprite beside good ones is what people notice. Bring the average ones up before polishing the best.

## 12. What a base set can't do

Useful for answering requests. Everything here needs a NewGRF or a change in the game itself.

- **Nothing new, only new pictures.** A base set fills the original game's sprite slots. It can't add houses, industries, vehicles, stations or
  objects, and it can't change names, prices, speeds, dates or how often a house is built.
- **No variants, no rotations.** Each slot is one picture. It can't vary by tile, neighbour, town or season (only by climate and what the game itself
  distinguishes, such as snow, construction stages and house variants). A house always faces the same way.
- **Fixed footprints and layouts.** Tile sizes, bounding boxes and industry layouts are the game's. A layout often uses the same tile picture several times: the twin
  headframes of a coal mine, the three equal blocks of a factory or printing works. So put nothing unique (a name, a tower) on such a tile, and make the
  copies join into one larger building.
- **Shared pictures.** Some sprites serve several objects (section 6) and must suit all of them.
- **Track doesn't know its neighbours.** A piece looks the same whether or not the next tile has track, so it can't show a buffer or a dead end. Two pieces that
  meet at a tile edge with nothing beyond look like a bend. A raised beam loses a few pixels in front of a tile that stands on a foundation.
- **Height:** OpenTTD assumes buildings are at most 200 px high at 1x. Higher ones can leave drawing errors.
- **Smoke and sparks** start where the game's code says (section 8).
- **Signal side** is each player's own setting, "Show signals" (left, driving side, right; older versions: "Show signals on the drive side").
- **Water** can only be a brighter or darker version of the game's animated blue (section 4).
