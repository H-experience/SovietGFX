# Checking your work

Sheets first (seconds), then the automatic checks, then **the game**, which is what counts: sheets cannot show seams, wrong offsets or
palette problems. What to look for, and who should look, is in [qa.md](qa.md). All scripts: [TOOLS.md](../TOOLS.md).

Every recipe starts in the repo root with `. tools/sgfx/env.sh` (bash; puts the right `python3` on PATH). `BUNDLE` is the folder that
[`make bundle`](build.md#build-the-set) made, for example `sovietgfx-20261224-master-g1234567`. Put pictures into `qa/` (git-ignored).
Game tests run offscreen and silent: no window opens.

## Take a screenshot of a place

**In a savegame** (any: your own, or a [check savegame](qa.md#check-savegames-show-exactly-what-changed)):

```bash
tools/sgfx/saveshot.sh BUNDLE town.sav qa/new centre:128:128 mine:96:121:normal:1280x720
```

The arguments after the output folder are `name:x:y`, then optionally `big` (4x, the default) or `normal` (1x) and the size. x and y are the tile, as the land info tool
in the game shows it. Run it again with OpenGFX or the last release as BUNDLE and another folder for a before/after pair.

**On a fresh map:**

```bash
tools/sgfx/ingame.sh BUNDLE SovietGFX qa/map.png 1985 12345            # the whole map, 1x, 8bpp
python3 tools/sgfx/towntile.py qa/map.png 128                          # the biggest town's tile (snow fools it: pick by eye)
tools/sgfx/ingame.sh BUNDLE SovietGFX qa/town.png 1985 12345 8256      # tile 8256 (x 64, y 64) at 4x, 32bpp
```

TILE is `y * 128 + x`. `ingame_climate.sh` does the same in another climate. The pictures are big: crop them (`detail_crop.py`, `tilecrop.py`, `towncrop.py`).

**Of things a test AI builds:**

```bash
tools/sgfx/yard.sh BUNDLE qa/yard tools/sgfx/ends_ai                   # every spot the AI names
tools/sgfx/yard.sh OTHER_BUNDLE qa/yard_old qa/yard/yard.sav           # the same yard with another set
```

## Diagonal track in front of everything

Test every rail type with *diagonal* track directly in front of bridge, depot, station, crossing, slope and tunnel, at both ends and on both
axes. The owner found this in 1.2.1: the rails of bridge ramps covered the first piece of diagonal track, and with straight track nobody
could see it. `ends_ai` builds exactly this, one spot per rail type and axis (`0x` … `3y`: rail,
electrified rail, monorail, maglev). Building and photographing takes several minutes, so run it in the background:

```bash
SIZE=7400x3700 tools/sgfx/yard.sh BUNDLE qa/ends tools/sgfx/ends_ai
```

It prints what it could not build and then returns 1. For a new test copy `ends_ai` and change the name and short name in `info.nut`.

## Bridges

`tools/sgfx/under_yard.sh BUNDLE qa/under` builds every bridge type over tracks, roads and canals in about ten seconds; then
`tools/sgfx/yard.sh BUNDLE qa/under qa/under/yard.sav rx1 ry2 oy1` photographs it. Look for piers on a track or road and posts that end in the air on slopes.

`bridge_view.py OUT.png --types 0,9 --lengths 4,5 --height 3 --kind road` puts whole bridges together from the sprites in a second, in the game's colours. In the game: `bridge_ai` builds
all 13 types on both axes for rail, road, monorail and maglev, with 3 to 9 tiles, over a dip and a deep valley, a vehicle on each. The AI needs a quarter of an hour, so keep the `yard.sav`.

```bash
WAIT=3000 SIZE=11600x6000 JOBS=1 tools/sgfx/yard.sh BUNDLE qa/bridges tools/sgfx/bridge_ai ry        # spots rx ox mx gx, ry oy my gy
AI=tools/sgfx/bridge_ai tools/sgfx/saveflicker.sh BUNDLE qa/bridges/yard.sav qa/flicker/br ry:80:35:0
```

Aircraft: `YEAR=2030 tools/sgfx/yard.sh BUNDLE qa/planes tools/sgfx/plane_ai` flies every type between two airports.

## Stations

`station_ai` builds stations with 1, 2, 3, 4 and 8 platforms, 1 to 7 tiles long, on both axes, 8 platforms built one at a time, and some of each other rail type,
with trains waiting in them. Spots: `rx_4` (rail, X axis, 4 platforms, long ones), `rxs_4` (short ones), `rx_one`, `ex`, `mx`, `gx`; the same with `y`.

```bash
YEAR=2030 SIZE=3840x2160 JOBS=4 tools/sgfx/yard.sh BUNDLE qa/stations tools/sgfx/station_ai       # add spots to photograph only those
```

Airports: `YEAR=2010 tools/sgfx/yard.sh BUNDLE qa/airports tools/sgfx/airport_ai` builds all nine types with aircraft, and road depots, which stand on the same
concrete (2634). `CLIMATE=arctic SNOWCOV=100` puts them in the snow. The flicker test there: `AI=tools/sgfx/airport_ai tools/sgfx/saveflicker.sh BUNDLE qa/airports/yard.sav ...`.

Fields: `FAST=1 YEAR=1980 tools/sgfx/yard.sh BUNDLE qa/fields tools/sgfx/fields_ai` builds farms on flat land and hills and waits three years for all stages and
fences; `CLIMATE=arctic SNOWCOV=0` or `CLIMATE=tropic DESERT=0` for the others. `FAST=1` runs without a picture, years in seconds (for AIs that only wait).

Trees: `YEAR=1980 TREES=2 tools/sgfx/yard.sh BUNDLE qa/woods tools/sgfx/woods_ai` runs a double track, signals and a road through woods of all ages, with a few
hills. `CLIMATE=arctic SNOWCOV=100` is deep snow, `CLIMATE=tropic DESERT=100` desert.

## All checks at once

```bash
tools/sgfx/check_all.sh            # --fast leaves out the slowest
```

One line per check: PASS, FAIL or SKIP, with the command that would enable a skipped one. Exit code 1 on any FAIL. A green run does not mean
that the sprites look good. The checks one by one:

| Tool | Shows |
|---|---|
| `track_check.py`, `mono_check.py` | all 63 flat track combinations: covered rail or beam pixels, bits of track that isn't there (both must be 0 for monorail / maglev; its "cut" count is 32 in maglev, known and hardly visible: it must not grow). They read the composites in `qa/rc`, which a fresh clone doesn't have: make them with `tools/sgfx/render.sh 1005-1036` and, only after a change to monorail or maglev, `tools/sgfx/mono_build.sh`. That takes 15 minutes and leaves render noise in some 500 files: commit those of the ids you changed, `git restore` the others |
| `redraw_scan.py` | house, industry and object sprites wider than the area the game redraws when their tile changes ([why](traps.md#flicker)); must be 0 |
| `bridge_joints.py --check` | pixels a bridge joint has in two sprites, which flicker (must be 0; the build scripts clear them) |
| `black_scan.py [--all]` | near-black pixels: faces in one plane, closed cuts ([alignment.md](alignment.md#camera-ground-tiles-houses)) |
| `stale_ground.py`, `lots.py --check` | old ground in other sprites ([ground.md](ground.md#checks-after-a-repaint)) |
| `canvas_audit.py` | sprites cut off by the render canvas |

The check for raw magenta (a missing `cc=True`) by hand:

```bash
python3 - <<'E'
import glob,numpy as np; from PIL import Image
for f in glob.glob('sprites/soviet/z4/*[0-9].png'):
    a=np.asarray(Image.open(f).convert('RGBA')).astype(int)
    if (((a[...,3]>128)&(a[...,1]<60)&(a[...,0]>150)&(a[...,2]>150)).sum()>20): print(f)
E
```

More tools to run by hand:

| Tool | Shows |
|---|---|
| `overhang_audit.py`, `bbox_audit.py`, `alpha_audit.py` | pixels outside OpenGFX's sprite or the bounding box, or opaque where OpenGFX is transparent |
| `depth_table.py`, `depth_compare.py` | how far 8bpp is from 32bpp, per sprite group or for two shots of one view |
| `roadshift.py`, `climveh_shift.py`, `shipshift.py` | vehicles against OpenGFX's position ([alignment.md](alignment.md#vehicles)) |
| `tools/sgfx/blend.sh tools/sgfx/tree_embed_scan.py qa/trees.json` | which sprites contain trees from `treeplace.py` and must be re-rendered when `wood_trees.py`, `terrain_trees.py` or `climate_trees.py` change. **Needs Blender** |

## Contact sheets

| Tool | Shows |
|---|---|
| `sheet.py OUT.png IDS [--ours]` | OpenGFX's sprite next to ours; the red dot is the origin |
| `townsheet.py OUT.png GND+BLD ... --ours` | a house on its plot, for example `1487+1488` |
| `infrasheet.py`, `extrasheet.py`, `climate_sheet.py`, `climate_z4sheet.py`, `detail_montage.py` | area sheets, our sprites in a grid or a row |
| `indsheet.py`, `climate_indsheet.py` | whole industries. They need `qa/ref/build_industry.h` and `qa/ref/tiles.txt`, made from OpenTTD's tables, which are **not in the repo**: use `ingame_ind.sh` instead |
| `cc_sheet.py OUT.png FIRST ... [--old REV]` | vehicles in any company colour as the game shows them, 32bpp or 8bpp, next to an older revision |
| `vehsheet.py`, `vehz4.py`, `railsheet.py`, `climveh_sheet.py`, `ind_shipz4.py` | vehicles in all 8 directions, at 1x and 4x |
| `track_sheet.py`, `bridge_sheet.py`, `signal_sheet.py`, `mono_layout.py`, `station_sheet.py` | track tiles as the game stacks them, bridge heads with the track before them, signals in all slots, a small monorail map, whole stations |
| `terrain_preview.py`, `climate_tilepreview.py`, `tree_preview.py`, `water_preview.py` | a ground on hills, a ground on a flat field, a patch of forest, an island |

## Test games by subject

| Script | Builds or shows |
|---|---|
| `ingame_ind.sh`, `climate_ingame_ind.sh` | every industry |
| `infra_ingame.sh`, `climate_infra_ingame.sh`, `extra_ingame.sh` | a rail and road yard; the same in another climate; catenary and signals |
| `railgame.sh`, `vehgame.sh`, `climveh_ingame.sh` | trains and ships; road vehicles; arctic / tropic vehicles |
| `yard.sh BUNDLE OUT tools/sgfx/veh_ai` | every road vehicle on a ring road with bends, humps, stops and a depot, every engine with a train on loops with all eight headings |
| `ind_aptgame.sh`, `ind_dockgame.sh`, `trams_ingame.sh` | all airport types; docks; trams, canals, locks and aqueducts |
| `junction_ingame.sh`, `signal_ingame.sh` | all junctions; signals on either side |
| `monogame.sh`, `mono_shot.sh`, `mono_portals.sh` | monorail and maglev: a test yard, shots from a savegame, tunnel portals per climate |
| `water_ingame.sh`, `water_hills_ingame.sh`, `water_canal_ingame.sh` + `water_diff.py` | water at every zoom level, in two animation steps |
| `glow_film.sh` + `glow_diff.py`, test AI `glow_ai` | flames and lamps as a film, what changes in it, GIFs ([glow.md](glow.md)) |
| `LAND=generated YEAR=1990 yard.sh`, test AI `ship_ai` | ships in all eight headings on a ring at sea, waiting at docks on all four sides, in locks and on aqueducts of both axes |
| `yard.sh BUNDLE OUT tools/sgfx/garage_ai` | road and rail depots of every type in all four directions, vehicles going in and out. No trams: the original vehicles have none |
| `LAND=generated YEAR=1990 yard.sh`, test AI `depot_ai` | ship depots on both axes, on sea, canal and river, with four sizes of ships going through; film them with `glow_film.sh` |
| `fx_ingame.sh` | smoke and sparks: several shots of one tile |
| `flicker_ingame.sh`, `ind_flicker.sh`, `mono_flicker.sh` + `flicker_diff.py` | flicker, below |

## Flicker test

`tools/sgfx/flicker_ingame.sh` takes `screenshot viewport` (built from partial redraws) and
`screenshot normal` (full render) in the same tick, with trains, buses and planes moving.
`flicker_diff.py` must report 0 differing pixels, as OpenGFX does. ZOOM 0 / 1 really zooms the view
(`zoomto`) and compares it with `screenshot big`. Its scene has no town houses: for those, use a town with buses. A few differences
come from trees that have just grown; look at each one before you call it that.

```bash
tools/sgfx/flicker_ingame.sh BUNDLE qa/flicker 2 && python3 tools/sgfx/flicker_diff.py qa/flicker     # 1x; ZOOM 0 is 4x
tools/sgfx/saveflicker.sh BUNDLE town.sav qa/flicker/town centre:128:128 street:120:131:0      # the same at any place in a savegame
```

For a save made by a test AI (yard.sh's `yard.sav`) add `AI=tools/sgfx/veh_ai`: without that AI the game opens its script window over the view
and almost every pixel differs.

## Traps of the test games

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
