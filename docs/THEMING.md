# Making a themed OpenTTD base set from this repo

SovietGFX is an OpenTTD **base graphics set**: a fork of OpenGFX in which ~3500 sprites are replaced by
our own renders, at 8bpp plus 32bpp with 1x/2x/4x zoom. A base set is client-only, so it works on any
vanilla server. Everything here is generated from Python: Blender models for buildings and vehicles, and
painted 2D tiles for ground and water. Another theme (cyberpunk, Wild West, Mars colony…) can therefore
reuse the whole pipeline. Change the materials and colours, the global grade and the light, and add new
models where the shapes must change.

This file is the map. Read it before touching anything: it took a long night of trial and error to learn,
and every pitfall below cost hours.

## 0. Quality and responsibility (read this first)

A base set is not a mod hidden in a forum thread: once it is on BaNaNaS it shows up in the game's own
**base graphics menu**, next to OpenGFX. Many players see it, and with AI tools anyone can now generate one
overnight. That makes quality your responsibility, not an optional extra. What we learned with SovietGFX:

- **Don't rush the first release.** SovietGFX 1.0 went out after one night of work; players found cut-off
  sprites, inconsistent storey heights, too-bright roofs, mis-facing signals, flickering tiles and junction
  artefacts within hours. Start at **0.x**, label it work in progress, and only call it 1.0 when it holds up.
  BaNaNaS never lets a version number go down again.
- **Be open about how it was made.** Say plainly in the description, the README and your posts that the
  set was made with AI help and how. Hiding it costs far more trust than saying it.
- **AI output needs human control.** Nothing ships that nobody has looked at in game: play it, zoom in at 4x,
  look at 8bpp too, in every climate you replace. "Let it run overnight" gives you a first draft, not a release.
- **Independent review before every merge.** Have a separate reviewer (another agent or a person) check each
  area in game against master and OpenGFX, with the critic mindset of a skeptical long-time player. In 1.2 the
  reviewers caught a branch that didn't build from git, an 8bpp regression and a flickering bulldozer that the
  authors had all called done.
- **Nothing worse than OpenGFX.** If a sprite isn't clearly better than the OpenGFX one it replaces, keep
  OpenGFX's. A half-finished replacement is worse than none.
- **Listen and fix.** Take player feedback seriously, answer it, fix what is right, and say what you can't fix
  (engine limits) and why. Keep a backlog (docs/BACKLOG.md) and section 9 of this file honest.
- **Respect the OpenTTD team and community.** Keep the GPL and the OpenGFX credits, follow BaNaNaS rules,
  and if the developers set rules for base sets or AI-made content, follow them.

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
                   near-greys take a neutral entry, only painted ground and water get a same-hue light/dark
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
  └─ jobs_water.py    jobs_extra.py  jobs_climates.py   jobs_trams.py
```

There are three ways to make a sprite, and every job uses exactly one of them:

| How | Used for | Command |
|---|---|---|
| **Blender render** (`tools/sgfx/render.py` runs `models/<model>.py: build(**args)`) | houses, industries, vehicles, trees, stations, bridges | `blender -b -P tools/sgfx/render.py -- OUTDIR IDS…` then `palettize.py OUTDIR IDS…` |
| **Render, then composite over the grass** | roads, track, crossings, tunnels: anything lying on the ground | `tools/sgfx/infra_build.sh MODEL…` (render, `infra_post.py`, palettize) |
| **Painted in 2D (no Blender)** | ground tiles, fields, water edges, sea, foundations | `terrain_gen.py`, `water_gen.py`, `extra_found.py`, `climate_terrain.py` |

**Never** run `render.py` on painted ids: their models (`terrain_ground`, `water_painted`, `extra_found`) build nothing.
`tools/sgfx/rebuild_all.sh` knows which job goes which way and re-makes everything.

`tools/sgfx/palettize.py` takes a render, which is an RGBA image at 4x supersampling, and writes:
- `sprites/soviet/png/<id>.png`: the 8bpp DOS-palette sprite.
- `sprites/soviet/z1|z2|z4/<id>.png`: 32bpp at 1x, 2x and 4x, plus `<id>_m.png`, an 8bpp company-colour mask.
- `sprites/soviet/meta/<id>.json`: sizes and offsets. There is one file per sprite, so branches merge without conflicts.
- `sprites/soviet/soviet.pnml`: regenerated from all the meta files (`palettize.py --pnml`).

Climate-grf sprites use the ids `100000 + base` (sub-arctic) and `200000 + base` (sub-tropical). `climate_pnml.py`
writes them into `arctic.pnml` and `tropic.pnml`; its `MIRROR` table reuses a base sprite unchanged.
Extra-grf sprites use ids from 90000 up, and only their file names use that id.

## 2. Where everything is (sprite id map)

| Area | Ids | Jobs | Models / generator |
|---|---|---|---|
| Town houses (temperate) | 1421–1575, 4405–4417 | jobs.py, jobs_town.py | models/bld.py, town.py |
| Monuments, parks, company statue | 1454–1457, 2632 | jobs.py | models/monuments.py |
| Ground: grass, clear, rough, rocky, concrete | 3924–4041, 1420 | jobs_terrain.py | terrain_gen.py (painted) |
| Fields, field fences | 4126–4296, 4090–4125 | jobs_terrain.py | terrain_gen.py / models/terrain_fences.py |
| Trees (all sets), roadside tree | 1576–1946, 4626 | jobs_terrain.py, climates | models/terrain_trees.py, climate_trees.py |
| Roads, lights, road works | 1313–1350, 1406–1419 | jobs_infra.py | models/infra.py |
| Track, fences, crossings, depots | 1005–1036, 1301–1308, 1370–1377, 1063–1068, 1408–1413 | jobs_infra.py | models/infra_rail.py, infra_bld.py |
| Signals (base), stations, bay stops | 1275–1290, 1069–1086, 2692–2723 | jobs_infra.py | models/infra*.py, infra_station.py |
| Tunnels, bridges | 2365–2396, 2437–2580 | jobs_infra.py | models/infra_tunnel.py, infra_bridge.py |
| Industries (temperate) | 2011–2183, 2293–2340 | jobs_industry.py | models/industry_*.py |
| HQ, transmitter, lighthouse, airports, docks | 2601–2691, 2727–2732, 4070–4075 | jobs_industry.py | models/industry_objects.py, industry_airport.py |
| Road vehicles | 3092–3607 (8 directions each) | jobs_vehicles.py | models/veh.py, trucks.py, vparts.py |
| Trains, wagons | 2733–3016 | jobs_rail.py | models/rail.py, rail_loco.py, rail_future.py |
| Ships, aircraft (+ rotors) | 3669–3700, 3741–3904 | jobs_rail.py | models/ships.py, planes.py |
| Sea, shores, rivers, canals, sea rocks | 4061–4069 + extra 90000–90411 | jobs_water.py | water_gen.py (painted) |
| Catenary, extra signals, drive-through stops, one-way, waypoints, foundations | extra 91000–92089, base 990–1003 | jobs_extra.py | models/extra_*.py, extra_found.py |
| Trams, sloped track, locks, aqueducts | extra 93000+ | jobs_trams.py | models/trams*.py |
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
- The grade cannot add colour that a model does not have. Near-grey houses need an accent in the model (docs/BACKLOG.md,
  "Colour accents and flat roofs").

## 4. Rules that keep sprites lining up

- **Camera:** orthographic at (60°, 0, 135°), tile = 16 × 16 m, 45.25 px per metre at 1x, rendered at 4x supersampling.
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
  flag the magenta stays raw in 32bpp; the scan in section 5 catches it. Industries use the same range for
  their random colour.
- **Water:** water pixels must keep OpenGFX's animated palette indices (217–223); 32bpp water carries an
  8bpp mask with those indices. See water_gen.py. Random per-pixel indices look rich at 4x/2x/1x, but
  OpenTTD makes the zoomed-out levels by point-sampling the 1x sprite, so they sparkle there: every sprite
  that holds water (sea, shores, river / lock water, aqueducts) therefore has explicit out 2x/4x/8x levels
  (32bpp + mask and 8bpp) with a smooth, lattice-periodic phase ramp (water_zoomout.py, `calm_index`; meta
  keys `o2/o4/o8`, `p2/p4/p8`). Sprites without water get none. palettize.py writes a meta without them:
  after re-palettizing an aqueduct, run trams_water.py (it restores the water and the out levels).
- **Water pixels all animate (the colour of the water):** an animated pixel can only change the brightness of
  OpenTTD's navy palette colour, never its hue. 1.2 tried making ~65% of the water pixels *still* steel-grey
  pixels (no mask) to get a grey steel blue; the review found it read as grey/blue "denim" noise at 4x and in
  canals, the shallow band as blue dots on brown, and an 8bpp dither lattice. The owner's rule stands: the old
  pattern at full animation strength up close, frozen from out 4x. So every water pixel animates again
  (`water_index`, the old random-phase pattern); the shore's shallow band is a soft 32bpp brightness lift of
  the animated pixels (`SHALLOW_LIFT`), never a density of other-coloured pixels. The still-pixel code stays
  behind `STILL_WATER=1` for experiments. Aqueducts (trams_water.py) are all-animated as before; do not run
  `water_restyle.py` on them.
- **Snow on sub-arctic industries:** one rule, set by where the game founds each industry
  (`climate_industry_common.old_snow`).
  - Forest: always above the snow line, so deep in snow.
  - Farm: always below the snow line, so no snow at all, buildings or grounds.
  - Gold mine, paper mill, printing works and the arctic copy of the oil wells: either side of the line with one
    set of sprites, so a thin old dusting in patches on roofs, over bare yards. Never closed white sheets.
  - Sprites shared with the other climates (coal mine, power station, food plant...): bare.
- **Faces in one plane:** overlapping boxes with a common face plane shade pure black in Cycles where they
  overlap (corners, coping lines, sign backgrounds). `models/industry.py` `decoplanar()` moves such faces 0.2 mm
  apart at the end of every industry build. `black_scan.py` counts near-black pixels: run it after rendering
  (0 to a few per sprite is normal). Models outside the industry modules need the same care.
- **Thin details at 1x:** wires and cables come out 2–3 px wide in 8bpp. Accept that, or draw them as single pixels.

## 5. Checking your work

| Tool | Shows |
|---|---|
| `sheet.py OUT.png IDS [--ours]` | OpenGFX's sprite next to ours; the red dot is the origin |
| `vehsheet.py`, `vehz4.py`, `railsheet.py` | vehicles in all 8 directions, at 1x and 4x |
| `townsheet.py`, `indsheet.py`, `infrasheet.py`, `extrasheet.py`, `climate_sheet.py` | area sheets, including multi-tile layouts |
| `ingame.sh BUNDLE SovietGFX OUT.png YEAR SEED [TILE]` | a real OpenTTD 16 game, offscreen and silent: giant 8bpp shot, or a 4x 32bpp shot of TILE |
| `ingame_ind.sh`, `infra_ingame.sh`, `extra_ingame.sh`, `railgame.sh`, `ingame_climate.sh` | the same, with a test AI or game script that builds every industry, a rail/road yard, catenary and signals, trains and ships, or another climate |
| `towntile.py GIANT.png 128` | the biggest town's tile, for the TILE argument (snow fools it: pick by eye) |

Always check in game. Sheets cannot show seams, wrong offsets or palette problems.

Find raw magenta (a missing `cc=True`):

```
python3 - <<'E'
import glob,numpy as np; from PIL import Image
for f in glob.glob('sprites/soviet/z4/*[0-9].png'):
    a=np.asarray(Image.open(f).convert('RGBA')).astype(int)
    if (((a[...,3]>128)&(a[...,1]<60)&(a[...,0]>150)&(a[...,2]>150)).sum()>20): print(f)
E
```

## 6. Pitfalls we hit (save yourself the hours)

- **Test in a fresh bundle.** `make bundle` makes a `sovietgfx-<date>-…/` folder, and an old one stays next to it.
  Delete old bundles (`rm -rf sovietgfx-2026*/`) before testing, or you test stale grfs.
- **Map seed:** OpenTTD ignores `generation_seed` in the config. Use `-G SEED`; ingame.sh does.
- **Screenshot timing:**
  - `scrollto` only moves the view on the next frame, so ingame.sh scrolls at start and takes the shot a game month later.
  - `quit` in a script ends the game before the screenshot is written, so the harness polls for the file instead.
  - The null video driver cannot take screenshots: use `SDL_VIDEODRIVER=offscreen -v sdl`.
- **GIMP:** if `gimp-console` is installed, OpenGFX's Makefile regenerates its `*.gimp.png` sources and breaks
  them. `Makefile.config` sets `GIMP :=` to prevent this. Leave it.
- **Build tools:** the `.obg` step needs `grfid` from grfcodec. Without root: `apt-get download grfcodec`, then
  `dpkg-deb -x`, then copy into `~/.local/bin`. NML must be 0.9 or newer; it is in `.venv`.
- **NML cache:** NML caches by file time only. nmlc_override clears `.nmlcache` by itself when `finish.VERSION`
  or the GRADE constants change (`.nmlcache/sgfx_stamp.txt`): bump `VERSION` after changing finish.py.
- **8bpp = 32bpp:** what a player sees in 8bpp is finish.py's quantisation of the z1 sprite, not palettize's png/
  (sheets show the raw file; `finish.py OUTDIR IDS` writes the finished ones). Measure with `depth_compare.py`
  on the same view in both blitters (regional OKLab |dL|, |dChroma|, hue) and `depth_table.py` on the sprite
  files (chroma and hue per group and climate). `SGFX_NO_FINISH=1` builds without it.
- **Ground outlines at 4x:** ground tiles copy OpenGFX's 1x outline, which blown up is an 8 x 4 px staircase
  wherever two different grounds meet. finish.py fills the stair notches at 2x/4x (outline only grows, so no
  gaps). Unreplaced OpenGFX grounds that are copies of one we replaced (the paved plot of the palace, cinema,
  offices) get our sprite automatically (`palettize.ground_aliases`). Overlays cut by a tile outline (track
  and tram overlays, junction pieces) get the same notches filled from their uncut render
  (`infra_post.fill_notches`, run by `infra_post.py --zooms`; only adding pixels, so no flicker).
- **Ground that covers the map:** a tile sprite repeats, so any blob with an outline (snow patch, dome) turns into
  a pattern. Judge a 20 x 20 field at 1x first, then hills. Snow is fine crumbs plus soft drifts, no patches
  (climate_terrain.snow_cover). Lit slopes are capped per material (terrain_gen.LIT_CAP; for pavement and
  asphalt infra_post.LIT_CAP_*); sloped roads and track embed the ground sprite, so run infra_post again after
  repainting sloped snow. Climate ground has its own 8bpp classes in finish.py (olive ramp, snow, thin snow).
- **8bpp palette:** the teal ramp turns foliage turquoise. finish.py's foliage class re-quantises trees and
  fences from z1 at build time without it, so `terrain_gen.py --remap IDS` is no longer needed (its output
  is overwritten by finish.py anyway).
- **Climate grfs** replace base sprites again in sub-arctic and sub-tropical. A temperate-only fix does not
  show there until it gets a climate copy or a MIRROR entry.
- **Shared slots:** some sprite ids are used by two features. 2634 is both the airport concrete and the road
  depot yard; 4626 is the roadside tree. Check `jobs.JOBS` for duplicate ids after every merge.
- **`.gitignore`:** a pattern such as `png/99*.png` (meant for test ids) silently hid the foundations 990–999.
- **Blender:** Debian's build has no GPU support. Use blender.org's build with `SGFX_GPU=OPTIX`. Per-sprite setup
  dominates the time, so run a GPU process and a CPU process on halves of the job list rather than relying on the GPU alone.
- **Disk space:** render into `qa/` inside the repo (git-ignored), not `/tmp`, which may be a small tmpfs.
- **Statue slot:** `1454` is built many times per town. Unique landmarks belong in the church slot
  (1434–1436, once per town) or the stadium slot.

## 7. Releasing on BaNaNaS (the in-game content list)

- Declare the set 32bpp: `REPO_BLITTER = 32bpp` in Makefile.config, or OpenTTD may pick the 8bpp blitter
  and nobody sees the 32bpp/4x sprites.
- Tag the release (`git tag -a 1.0`); the build takes its version from the tag. Then `make bundle_tar`.
- BaNaNaS rejects `license.txt` when the licence is GPL v2: remove it from the tar before uploading
  (`tar xf X.tar && rm X/license.txt && tar cf X-bananas.tar X`). The description may be at most 511 characters.
- Upload on https://bananas.openttd.org/manager in ONE tab: each "Upload new content" click starts a new
  session and throws away the previous upload. Order: terms box, upload the tar with "Add", "Auto-fill",
  check the fields (project site, GPL v2, `>= 14.0`), Validate, Publish.
- GPL needs the source available: make the repo public before publishing.
- Before releasing, test that the set works on a vanilla server: a local dedicated server with OpenGFX and
  a client with your set (`-n 127.0.0.1:PORT`) must join without NewGRF mismatches.

## 8. Bugs players found after 1.0, and the rules that prevent them

These all looked fine on sprite sheets and in still screenshots. They only show in a running game.

**Flicker when vehicles pass ("only when a train/bus/plane is near").** When something moves, OpenTTD redraws
only a small rectangle and draws the sprites that touch it. Two rules keep partial and full redraws identical:
- A parent sprite's rectangle must cover its child sprites. OpenTTD drops a parent's children (track on
  foundations, glass on station roofs) when the parent's rect misses the dirty area. Sprites that other
  sprites stand on keep OpenGFX's full rect: job flags `NOCROP` and `rect=`.
- A sprite must not draw outside its bounding box where OpenTTD doesn't sort it against neighbours
  (station roofs, bridge decks, trusses and pylons that overhang the tile). Keep every part inside its tile.
- Children placed relative to the parent's top-left corner (station glass, switchyard sparks, the house lift)
  move when the parent is cropped differently: palettize `unify=True` / `child_of=`.
- Test: `tools/sgfx/flicker_ingame.sh` takes `screenshot viewport` (built from partial redraws) and
  `screenshot normal` (full render) in the same tick, with trains, buses and planes moving.
  `flicker_diff.py` must report 0 differing pixels, as OpenGFX does. ZOOM 0 / 1 really zooms the view
  (`zoomto`) and compares it with `screenshot big`.
- Audits: `overhang_audit.py`, `bbox_audit.py` and `alpha_audit.py` compare every sprite with OpenGFX's.
- Engine quirks such as vehicles clipping through a bridge deck happen with OpenGFX too. Only fix what is
  worse than OpenGFX in the same scene.

**Vehicles in the wrong lane.** A vehicle's lane comes from its game position, but where it appears comes
from the sprite's offsets. Rotating a model around the origin is not enough. Measure every vehicle sprite
against OpenGFX's per direction (horizontal centre and bottom edge): `tools/sgfx/roadshift.py --write` writes
`veh_shift.json`, jobs pass it as `wshift`, and render.py applies it. Trains and ships have the same
correction (jobs_rail.py, shipshift.py). Re-measure after re-rendering: every direction should be within
0.5 px.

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

**Testing the wrong build.** `make bundle` does not replace an existing bundle folder from an earlier build or
a release (`sovietgfx-1.0/`). Delete all bundle folders before every test (`rm -rf sovietgfx-*/`), and
compare `md5sum sgfx1_base.grf` with the bundle's copy. When the player tests locally, move any copy
downloaded through Online Content (`content_download/baseset/<id>-SovietGFX-*.tar`) out of the way, because
both copies carry the same version.

**Release updates.** On BaNaNaS, use "Upload update" on the package page for new versions. Remove
`license.txt` from the tar and keep the description under 512 characters (section 7).

**Signals (found in 1.0).** OpenTTD's signal slots are named by the direction of the train they protect
(OpenGFX's `tmpl_signals` comments: "ne-sw", "sw-ne", ...). For every slot the lamps must face that approaching
train, exactly like OpenGFX's sprite for that slot. Our two Y-axis slots were mirrored, so players read the
travel direction backwards. Check every slot side by side with OpenGFX in game (`signal_ingame.sh`,
`signal_sheet.py`). Different signal types (path vs one-way path) must be distinguishable at a glance.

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
Water pixels all animate up close (section 4). When shore `_m.png` files appear or disappear, also delete the stale `sgfx*.grf` / `sgfx*.nml`, or make keeps the old grfs.
After deleting generated PNGs, delete `*.grf.dep` / `*.nml.dep`, or make fails on the missing files.

**Review.** Have a second, independent agent review risky changes (code + in-game) before merging. It caught
real problems both times.

## 9. What was never verified (as of SovietGFX 1.1): check these yourself

Everything else in this file was checked in game. These were only checked on sprite sheets, or not at all:

**Never seen in a running game**
- Track junctions on snow and desert ground; signals with left-hand traffic, and the final semaphore sprites.
- Monorail and maglev level crossings with closed barriers, and in towns (sheets only).
- Sloped track sprites (OpenTTD only shows them as red path reservations), tram tracks on crossings with catenary.
- The station building (vokzal): the test AI never builds one. Canal edges and river rapids (sheets only).
- Locomotives P36, TEP60, D1, DR1A, ER200, Lev2/Lev3, Millennium and all loaded wagon variants (sheets only).
- Diesel exhaust and pantograph sparks (never caught in a screenshot); switchyard sparks (offline composite only).
- Arctic forest industry, tropic water tower, lumber mill construction stages; road bridges beyond the test yard.
- Other blitters: OpenGL alignment, and 40bpp-anim (it crashes offscreen, also with OpenGFX).
- JGRPP; multiplayer only on a local vanilla dedicated server, never with many players.

**Known small flaws**
- A few stray sleeper bits on unusual junction tiles where neither of the overlapping tracks is built (how OpenTTD draws junctions).
- River rapids lose their foam at 4x zoomed out; at 8x out the sea shows a faint repeating pattern (old water and OpenGFX do too).
- 8bpp blitter only: some browns turn grey (the stele's earth circle, the iron pit), thin poles vanish at the alpha cut.
- Cheap-looking spots never redone: coal and ore heaps (smooth blobs), the steel mill ingot yard, the gold mine waste dump.
- Some original engines have no OpenGFX slot for a Soviet counterpart (L, TE3, TEM2, VL8, VL80, ChS2).
- Toyland and the smoke/spark of toyland industries are OpenGFX's (graded).

## 10. Process traps (how we lost time, so you don't)

- **Test the build you just made:** old bundle folders and a downloaded copy in `content_download/` with the
  same version fooled us twice. Delete bundles, compare md5s, move downloaded copies away when testing locally.
- **Agents and worktrees:** never use Claude Code's `EnterWorktree` while agents run (it pins their shells). Copy an
  agent's `qa/` screenshots out before removing its worktree, or the proof is gone.
- **Estimates:** an agent doing one area took about 1-2.5 hours; a full re-render of ~4000 sprites about 2-3 hours.
- **Have a second agent review** risky changes (code and in game) before merging; it found real bugs each time.
- **Players find what sheets can't:** flicker near vehicles, signal direction, lanes, rails at crossings and bridges,
  junction overlaps, water at zoom-out. Test those in a real game before every release (section 8 and the skill's checklist).
- **BaNaNaS:** one upload session per account (a second "Upload new content" discards the first), no `license.txt`
  with GPL, description <= 511 characters, "Upload update" for new versions. Browser automation can't hand over files
  above 10 MB, so the person uploads the file. Fill Vanilla OpenTTD minimum `>= 14.0`; leave JGRPP empty.
- **Releases:** set `REPO_BLITTER = 32bpp`, tag the version, `make bundle_tar`, strip `license.txt`, test the tar in a fresh
  game, make the repo public before publishing (GPL source).

**Same-day releases:** the set's internal version (obg `version`) is the commit date in days since 2000, and
OpenTTD uses it to pick the newer of two installed copies. Two releases on the same day get the same number; then
build the second with a bumped number: `make bundle_tar NEWGRF_VERSION=<previous + 1>`.
