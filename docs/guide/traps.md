# Traps

Each of these cost us hours. Traps that belong to one subject are on its page: [ground and water](ground.md), [test games](testing.md#traps-of-the-test-games),
[track, bridges, signals, smoke](alignment.md), [releasing](release.md).

## Building

- **PATH:** `make` calls `python3`, NML and `grfid`. Put `.venv/bin` and `~/.local/bin` first on PATH for every build, also in
  background jobs and in a fresh clone (it has no `.venv` of its own).
- **Did it really build?** A build in the background, or one piped into `grep` or `tail`, returns the exit
  code of the wrong command. Check that the grf files are new, use `set -o pipefail`, and read the log.
- **Untracked sprite files:** new ids make new files in `sprites/soviet/{png,z1,z2,z4,meta}`. If they aren't committed, the build works for
  you and for nobody else. Before calling a branch done: `git status --short sprites/`, then build a clean clone.
- **NML cache:** NML caches by file time only. nmlc_override clears `.nmlcache` by itself when `finish.VERSION`
  or the GRADE constants change (`.nmlcache/sgfx_stamp.txt`): bump `VERSION` after changing finish.py (the grfs depend on that file, so `make` rebuilds them). `make -j` starts several
  compilers at once, and they raced on that stamp; it is now written to a temporary file and renamed. Do the same for
  anything else the wrapper writes.
- **GIMP:** if `gimp-console` is installed, OpenGFX's Makefile regenerates its `*.gimp.png` sources and breaks
  them. `Makefile.config` sets `GIMP :=` to prevent this. Leave it.
- **Deleted files:** after deleting generated PNGs, delete `*.grf.dep` / `*.nml.dep`, or make fails on the missing files. When `_m.png`
  files appear or disappear, delete the stale `sgfx*.grf` / `sgfx*.nml`, or make keeps the old grfs.
- **`.gitignore`:** a pattern such as `png/99*.png` (meant for test ids) silently hid the foundations 990–999.
- **Blender:** per-sprite setup dominates the time, so a GPU process and a CPU process on halves of the job list beat the GPU alone
  (`rebuild_all.sh` does this for long lists).
- **State between jobs:** render.py builds many jobs in one Blender process. A module global that one model sets
  (lumpy loads for lorries) leaks into the next job, so the result depends on render order. Reset it after the job.
- **Disk space:** render into `qa/` inside the repo, not `/tmp`, which may be a small tmpfs.

## Shared sprites and shared code

- **One sprite, several objects.** Look up every use of an id before giving it a meaning. 2095 is the refinery office *and* the airport office, so "Oil
  for the Motherland" hung on every airport; its sign must suit both. 2634 is the airport concrete and the road depot
  yard. The empty steel wagon is also the empty paper wagon. Check `jobs.JOBS` for duplicate ids after every merge.
- **Shared helpers change other areas silently.** `bld.crane`, `town._clip`, `treeplace` or a window material are used by towns, industries and
  climates alike. Nothing changes until somebody re-renders, and then sprites change that nobody is looking at. After changing a
  helper, find its users, re-render them in the same round, and look at them.
- **A half-transparent edge on a flat ground sprite flickers** at the tile's left and right tip: a partial redraw paints it over itself. That was the
  "fence flicker" of the airports at 4x. Grounds need the hard outline of the grass tile (`palettize.py` SLABS).
- **Climate grfs** replace base sprites again in sub-arctic and sub-tropical. A temperate-only fix does not
  show there until it gets a climate copy or a MIRROR entry. The other way round, OpenGFX's extra files can hide ours:
  its arctic and tropic wagon files did.
- **Some house slots are drawn off the tile's corner** (`tile_boxes.json`, "at"): 1454 by (6, 5), 1455 by (3, 3). A model that ignores it
  hangs over the road and is cut by the neighbour, as our first fountain was.
- **Slots that towns build often** (the statue slot `1454`, parks) must not hold a unique landmark. Those belong in the church slot
  (1434–1436, once per town) or the stadium slot.
- **8bpp = 32bpp:** what a player sees in 8bpp is finish.py's quantisation of the z1 sprite, not palettize's png/
  (sheets show the raw file; `finish.py OUTDIR IDS` writes the finished ones). Measure with `depth_compare.py`
  on the same view in both blitters and `depth_table.py` on the sprite files. `SGFX_NO_FINISH=1` builds without it.
  The teal palette ramp turns foliage turquoise, so finish.py's foliage class leaves it out.

## Bugs that only show in a running game

Players found most of these after 1.0. They all looked fine on sprite sheets and in still screenshots. See also
[vehicles in the wrong lane](alignment.md#vehicles), [crossings and junctions](alignment.md#track-crossings-junctions),
[signals](alignment.md#signals), [smoke](alignment.md#smoke) and [water at other zoom levels](ground.md#water).

### Flicker

**When vehicles pass ("only when a train/bus/plane is near").** When something moves, OpenTTD redraws
only a small rectangle and draws the sprites that touch it. Two rules keep partial and full redraws identical:
- A parent sprite's rectangle must cover its child sprites. OpenTTD drops a parent's children (track on
  foundations, glass on station roofs) when the parent's rect misses the dirty area. Sprites that other
  sprites stand on keep OpenGFX's full rect: job flags `NOCROP` and `rect=`.
- A sprite must not draw outside its bounding box where OpenTTD doesn't sort it against neighbours
  (station roofs, bridge decks, trusses and pylons that overhang the tile). Keep every part inside its tile.
  **Field hedges** have half of that room: a growing field redraws its own 64 columns, and the hedge of its NE or NW side is a piece that starts half a tile over.
  Each piece stays in its own 32 columns (`terrain_fences.SIDE`, cut exactly by `palettize.EDGE_CUT`).
  What the flicker test still counts in growing fields at 4x (up to about 130 pixels a view) is the right tip of the ground tile itself, 3 columns wide: the original
  tile outline lies one pixel to the right of the area the game redraws. OpenGFX has it too, 1x shows 0.
  Ground sprites aren't sorted at all: a bulldozer on a waste heap that stuck out 8 px above its diamond flickered.
- Children placed relative to the parent's top-left corner (station glass, switchyard sparks, the house lift)
  move when the parent is cropped differently: palettize `unify=True` / `child_of=`.
- **A slice of the old sprite stays behind when a house changes stage.** A changed tile redraws only its own 64 columns, 200 px up and 48 px down
  (at 1x, `MarkTileDirtyByTile`). Trees, crane jibs and fences must not stick out sideways: `render.py` slides plants inwards
  (`treeplace.keep_in_tile`), `palettize.py` cuts the soft edge and warns above 1 px, and `redraw_scan.py` checks every such sprite.
- A ground sprite is drawn before all buildings: whatever stands on it must stay inside its own diamond on screen (an HQ flag was cut off by the wing).
- An animated building (the airport radar, 2680-2691): the part that turns changes the light on the walls by a shade, and in 8bpp a wall then jumps between two
  palette colours. The job flag `steady=FIRST_ID` takes everything that stands still from the first frame. Render all frames together.
- Audits: `overhang_audit.py`, `bbox_audit.py` and `alpha_audit.py` compare every sprite with OpenGFX's.
- Engine quirks such as vehicles clipping through a bridge deck happen with OpenGFX too. Only fix what is
  worse than OpenGFX in the same scene.

The test for it: [testing.md](testing.md#flicker-test).

### Things that look cheap at 4x

- Ball-and-stick trees inside building models: use `models/treeplace.py`, not `kit.ball`.
- Changing the skeleton or the TOWN table in `wood_trees.py`, or the spruce in `terrain_trees.py`, changes every house, park and industry with a tree in it (`tree_embed_scan.py` lists them).
  An entry of its TREES table alone touches only the landscape (`wood=True` in the jobs).
- Toy-box vehicles on industry tiles: build them from `trucks.py` / `vparts.py` parts (`models/industry_vehicles.py`).
- Deep pits cut into tiles: OpenTTD crops a ground sprite 16 px below its diamond, so model a pit as one
  continuous terrain mesh and show each tile only through its own diamond (`models/industry_pit.py`).
