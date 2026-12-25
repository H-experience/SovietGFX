# How the build works

## Set up a machine (once)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt     # tested versions of NML, Pillow, numpy
cp sgfx.env.example sgfx.env                                       # then fill in the paths that differ
tools/sgfx/doctor.sh                                               # says what is missing and how to get it
```

- `sgfx.env` (git-ignored) holds this machine's paths: Blender, GPU type, OpenTTD, OpenGFX. `~/.config/sgfx.env` serves every clone; with that
  you don't need the local file. Both are read, the local one wins.
  A variable set in the shell wins. All scripts read it through `tools/sgfx/env.sh`.
- `grfid` comes from grfcodec: `apt install grfcodec`. Without root: `apt-get download grfcodec && dpkg-deb -x grfcodec_*.deb x`,
  then copy `x/usr/bin/*` into `~/.local/bin`. The `.obg` step needs it.
- Only for rendering: Blender 4.3 from blender.org (Debian's build has no GPU support).
- Only for the game tests: OpenTTD 16 (linux-generic) and, for comparisons and the server test, OpenGFX.

## Build the set

```bash
. tools/sgfx/env.sh            # bash: puts .venv/bin and ~/.local/bin on PATH for make
rm -rf sovietgfx-*/            # old bundles, so that you can't test the wrong one
make -j8 bundle                # sovietgfx-<version>/ (make bundle_tar: also the .tar)
```

The first build of a fresh clone takes about ten minutes; later ones use NML's cache. Look for the "N … sprites replaced" lines
in the output. When something looks odd: [traps.md](traps.md#building).

## From a job to the game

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
  ├─ jobs_small.py                          waypoints, snowy locks, disaster vehicles
  └─ jobs_climates.py + climate_jobs_*.py
```

`lots_spec.py` adds the plots and lawns at the end ([ground.md](ground.md#lots-lawns-and-yards-that-belong-to-the-landscape)).

There are four ways to make a sprite, and every job uses exactly one of them:

| How | Used for | Made by |
|---|---|---|
| **Blender render** (`render.py` runs `models/<model>.py: build(**args)`) | houses, industries, vehicles, trees, stations, bridges | `render.py`, then `palettize.py` |
| **Render, then composite over the grass** | roads, track, crossings, tunnels: anything lying on the ground | `infra_build.sh` (render, `infra_post.py`, palettize); monorail and maglev: `mono_build.sh` |
| **Lot: render, then `lots.py` lays the landscape's ground under it** | house plots, gardens, building sites, farm yards, well pads, HQ and airport lawns, stadium pitches (list: `lots_spec.py`) | as a Blender render: `palettize.py` calls `lots.py` |
| **Painted in 2D (no Blender)** | ground tiles, fields, water edges, sea, foundations | `terrain_gen.py`, `climate_terrain.py` (climates and all fields), `water_gen.py`, `climate_water.py`, `extra_found.py` |

Flames and lamps that the game animates come last, in a step of their own: `glow.py` ([glow.md](glow.md)).

You don't have to know which: these commands pick the right way and do every step after it.

| Command | Does |
|---|---|
| `tools/sgfx/render.sh ID\|A-B\|MODEL ...` | re-makes these sprites and writes the sprite lists. **Use this one** |
| `tools/sgfx/reground.py ID\|A-B\|MATERIAL ... [--dry-run]` | after changing a ground: that ground and everything drawn on it ([ground.md](ground.md)) |
| `tools/sgfx/rebuild_all.sh [--only AREA ...] [--no-build]` | everything, or an area: `town vehicles terrain water infra industry climates`; then builds |
| `tools/sgfx/mono_build.sh`, `infra_build.sh` | steps of rebuild_all.sh. By hand use render.sh; only the junction check needs mono_build.sh ([testing.md](testing.md#all-checks-at-once)) |

- `rebuild_all.sh` includes monorail and maglev with their junction overlays. `rebuild_plan.py STEP` prints which ids it takes for a step.
- A full run takes hours (not measured recently; about 5 s per Blender sprite). The painted parts take minutes.
- Long lists run as two Blender processes, GPU and CPU. **CPU and GPU renders have different noise**, above all with another Blender
  build such as Debian's: sprites whose model didn't change show up in `git status` too. Commit only what you meant to change.
  `CPU_BLENDER= tools/sgfx/rebuild_all.sh` uses only the GPU.
- **Never** run `render.py` by hand on painted ids: their models (`terrain_ground`, `climate_ground`, `water_painted`, `extra_found`) build nothing.
- Renders go to `qa/r`, composites to `qa/rc`, logs to `qa/` (git-ignored).

All scripts, one line each: [TOOLS.md](../TOOLS.md). Every script prints its usage with `--help`, except the few that
run inside Blender (`render.py`, `kit.py`, `mono_layers.py`, `track_layers.py`, `limb_axis_scan.py`, `tree_embed_scan.py`, `tree_species_render.py`): read the top of the file.

## The files of a sprite

`tools/sgfx/palettize.py` takes a render, which is an RGBA image at 4x supersampling, and writes:
- `sprites/soviet/png/<id>.png`: the 8bpp DOS-palette sprite.
- `sprites/soviet/z1|z2|z4/<id>.png`: 32bpp at 1x, 2x and 4x, plus `<id>_m.png`, an 8bpp company-colour mask.
- `sprites/soviet/meta/<id>.json`: sizes and offsets. There is one file per sprite, so branches merge without conflicts.
- `sprites/soviet/soviet.pnml`: regenerated from all the meta files (`palettize.py --pnml`).


Commit all of them, for every id you changed.

Climate-grf sprites use the ids `100000 + base` (sub-arctic) and `200000 + base` (sub-tropical). A base sprite that the climate grfs do not
contain (the airport lawns) gets its climate copy through the extra grf instead: `BY_ACTION_A` in `climate_pnml.py`. That script also
writes the climate grf ones into `arctic.pnml` and `tropic.pnml`; its `MIRROR` table reuses a base sprite unchanged.
Extra-grf sprites use ids from 90000 up, and only their file names use that id. **Reserve a block for each area
before branches start** ([sprite-map.md](sprite-map.md)): two 1.2 branches both took 94000.

## The build-time grade (finish.py): colour, lightness and 1x clarity without re-rendering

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

`SGFX_NO_FINISH=1` builds without finish.py, `SGFX_NO_GRADE=1` without the grade of OpenGFX's own sprites.
