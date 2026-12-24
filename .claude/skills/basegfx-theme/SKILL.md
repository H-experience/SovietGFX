---
name: basegfx-theme
description: Work on SovietGFX or another themed OpenTTD base graphics set made with this repo's pipeline (an OpenGFX fork with Blender-rendered and painted 32bpp/4x sprites). Use when asked to change, restyle, re-render or add a sprite (house, vehicle, track, industry …), repaint a ground, fix something that looks wrong or flickers in the game, take a screenshot of a place in OpenTTD, run the checks, build a test bundle or a release, or create a new theme (cyberpunk, western, sci-fi …) from this repo.
---

# Working on this OpenTTD base set

**QA is the most important part of all of this.** Making a sprite is easy; quality comes from looking at it in the running game, also by
someone who didn't make it. Plan more time for that than for making sprites.

[docs/THEMING.md](../../../docs/THEMING.md) is the map of the project. This page has the rules and the recipes. All commands run from the repo root.

## Rules that always hold

1. **Look at it in the game** before you call it done: 1x 32bpp first, then 1x 8bpp, then 4x, in every climate it appears in. Make sure the picture shows the thing.
   Say what you didn't check. Whether it is good enough is the owner's decision, not yours.
2. **Nothing may look worse than the OpenGFX sprite it replaces.** Otherwise keep OpenGFX's.
3. **Readable at 1x before detail at 4x.** [Design rules](../../../docs/guide/design.md).
4. **Never edit files in `sprites/soviet/` by hand,** and never run `render.py` on painted ids (ground, water, foundations). Use `render.sh`.
5. **A ground is part of many other sprites:** after repainting one, run `reground.py`, but only when the ground itself looks right.
6. **Company colour** (magenta) needs `cc=True` on the job.
7. **A shared helper** (`bld.crane`, `town._clip`, `treeplace`, a window material) changes everything that uses it: re-render and look at all of it.
8. **Commit every generated file** of the ids you meant to change, and no others. No pictures from `qa/`.
9. Don't trust an exit code through a pipe or from the background, or an old bundle folder. [Traps](../../../docs/guide/traps.md).
10. Never push to the OpenGFX remote. Keep the GPL and the OpenGFX credits. Publish only when the owner says so, never something nobody has reviewed in the game,
    and never a first version as 1.0. Say openly that the set is made with AI help.

## Before the first recipe

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt     # once per clone
cp sgfx.env.example sgfx.env      # edit it: paths of Blender, OpenTTD, OpenGFX. Not needed if ~/.config/sgfx.env has them
tools/sgfx/doctor.sh                                               # everything "ok"? It says how to get what is missing
. tools/sgfx/env.sh                                                # in every new bash shell: the right python3 and tools on PATH
```

If shell state doesn't persist between your commands (Claude Code), start each command with `. tools/sgfx/env.sh &&`.

## Recipe: change a house (or any other rendered sprite)

```bash
# 1. which id? A picture of all town sprites with their ids (label above the sprite)
python3 tools/sgfx/climate_z4sheet.py qa/town.png $(python3 tools/sgfx/rebuild_plan.py all --only town) --cols 16 --z 1
# 2. its job: model = file in tools/sgfx/models/, kind = the part of it that draws this house
python3 -c "import sys; sys.path.insert(0, 'tools/sgfx'); import jobs; print(*[j for j in jobs.JOBS if j['id'] == 1488])"
grep -n '"izba"' tools/sgfx/models/bld.py
# 3. edit the model, then
tools/sgfx/render.sh 1488
python3 tools/sgfx/townsheet.py qa/house.png 1487+1488 --ours       # ground + house at 1x, 8bpp, enlarged
python3 tools/sgfx/climate_z4sheet.py qa/house4.png 1488 --z 4      # the real 4x sprite (--z 2: 2x). Look at both
git status --short sprites/                                         # only your ids?
```

4. The same model function may draw other ids (construction stages, variants, climates): render those too. `render.sh` also takes a range or a model name (`render.sh bld`).
5. Build, and look at it in the game (recipes below). The [sprite map](../../../docs/guide/sprite-map.md) lists every area; [alignment rules](../../../docs/guide/alignment.md)
   apply when the size or position changes. Yard and lawn are separate: [lots](../../../docs/guide/ground.md#lots-lawns-and-yards-that-belong-to-the-landscape).

## Recipe: repaint a ground

```bash
# materials: grass bare0-2 rough0-4 rocks rocksb concrete field0-8 a_grass t_grass snow0-3 desert0-3 ... (table in ground.md)
python3 tools/sgfx/terrain_gen.py grass                     # temperate; climate_terrain.py for a_*, t_*, snow, desert and all fields
python3 tools/sgfx/climate_tilepreview.py qa/flat.png 3981 --n 20       # first id of the material
python3 tools/sgfx/terrain_preview.py qa/hills.png 3981 1               # not for concrete: it has no slopes
```

Both show the 8bpp sprite at 1x. To judge a small change of colour look at the 32bpp sprite: `--z 2`, or `2` instead of the last `1`.

Repeat until a large flat area looks right at 1x, in the game too. Only then:

```bash
python3 tools/sgfx/reground.py grass --dry-run              # what else holds a copy
python3 tools/sgfx/reground.py grass                        # repaints all of it and checks that nothing is stale
```

Then build and look at roads, track, tunnel portals (also their hoods), shores and house plots on that ground. Details: [ground.md](../../../docs/guide/ground.md).

## Recipe: add a new sprite

1. Find out what the slot is and which objects share it: [sprite-map.md](../../../docs/guide/sprite-map.md#what-an-original-sprite-is). See OpenGFX's: `python3 tools/sgfx/sheet.py qa/s.png ID`.
2. Add a job to the area's `tools/sgfx/jobs_*.py`: `add(ID, "model", args=dict(kind="..."))`. Extra-grf sprites need an id from a
   [free block](../../../docs/guide/sprite-map.md#id-blocks) and `extra=(file, n)`; `python3 tools/sgfx/extra_sprites.py FILE` prints n.
3. Draw it in a model module with `build(kind=..., **args)`. Copy a similar one; use `@site.apart` on `build()`. The [alignment rules](../../../docs/guide/alignment.md) tell where the origin is.
4. `tools/sgfx/render.sh ID`, then `python3 tools/sgfx/sheet.py qa/s.png ID --ours`: same place as OpenGFX's? The red dot is the origin.
5. `git status --short sprites/` lists **new** files: add them, or it builds only for you. Then build and look at it in the game.

## Recipe: build a test bundle

```bash
. tools/sgfx/env.sh && rm -rf sovietgfx-*/ && make -j8 bundle       # about ten minutes the first time; run it in the background
grep -h '^version' sovietgfx-*/sovietgfx.obg && ls -l sgfx1_base.grf       # new?
```

The folder `sovietgfx-<version>/` is the BUNDLE of the next recipes. `make bundle_tar` also makes a tar to hand to a tester.

## Recipe: take a screenshot of a place in the game

```bash
tools/sgfx/saveshot.sh BUNDLE SAVE.sav qa/new centre:128:128 mine:96:121:normal:1280x720      # name:x:y[:big|normal[:WxH]], x y = tile
tools/sgfx/checksave.sh qa/saves town:temperate             # no savegame? This makes one; places are in qa/saves/*.log
tools/sgfx/ingame.sh BUNDLE SovietGFX qa/map.png 1985 12345       # or a fresh map, the whole of it
tools/sgfx/yard.sh BUNDLE qa/ends tools/sgfx/ends_ai        # track in front of bridges, depots, stations, slopes, tunnels
```

`BLITTER=8bpp-optimized` in front of the command shows the 8bpp sprites. Which house stands where is random: photograph the centre of the check town at
`normal`, look for yours, then take that spot at `big`. If it isn't there, try another town in the log.

Same save, OpenGFX or the last release as BUNDLE, another folder: that is the before/after pair. More: [testing.md](../../../docs/guide/testing.md).

## Recipe: check

```bash
tools/sgfx/check_all.sh            # PASS / FAIL / SKIP per check; --fast is quicker. Commit first: "files" fails on uncommitted sprites
```

Then what a script can't see: the pictures from the game, next to the last release and OpenGFX. Track, bridges or stations changed? Run the `ends_ai` yard. Anything
moving near it? The [flicker test](../../../docs/guide/testing.md#flicker-test). Then [an independent review](../../../docs/guide/qa.md#the-review-process) of the branch, from a clean
clone, and after merges a whole-set critic. Check feedback against sources before acting on it.

## Recipe: release

```bash
tools/sgfx/release.sh 1.3                  # changelog.txt starts with "SovietGFX 1.3 (date)", all committed. Nothing leaves the machine
tools/sgfx/release.sh 1.3 --publish        # ONLY after the owner has played it and said yes: tag and GitHub
```

The BaNaNaS upload is done by a person on the website. Checklist and steps: [release.md](../../../docs/guide/release.md).

## Anything else

| Task | Read |
|---|---|
| A new theme: own repo, `rename_set.py`, then the look | [new-theme.md](../../../docs/guide/new-theme.md) |
| It flickers, builds oddly, or something else changed | [traps.md](../../../docs/guide/traps.md) |
| Colours too grey, too bright, wrong in 8bpp | [build.md, the grade](../../../docs/guide/build.md#the-build-time-grade-finishpy-colour-lightness-and-1x-clarity-without-re-rendering) |
| Flames or lamps don't move, or something should glow | [glow.md](../../../docs/guide/glow.md) |
| "Can the set do …?" | [engine-limits.md](../../../docs/guide/engine-limits.md) |
| Several agents at once (never use `EnterWorktree` then) | [agents.md](../../../docs/guide/agents.md) |
| Monorail and maglev | [MONO_DESIGN.md](../../../docs/design/MONO_DESIGN.md) |
| Which script does …? | [TOOLS.md](../../../docs/TOOLS.md), `NAME --help` |
