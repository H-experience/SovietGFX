---
name: basegfx-theme
description: Make or change a themed OpenTTD base graphics set with this repo's pipeline (SovietGFX, an OpenGFX fork with Blender-rendered and painted 32bpp/4x sprites). Use when asked to create a new theme (cyberpunk, western, sci-fi, …) from this repo, re-render or restyle sprites, add or replace a sprite, fix a sprite that looks wrong in game, build the set, or test it in OpenTTD.
---

# Themed OpenTTD base set: how to work in this repo

Read `docs/THEMING.md` first. It holds the architecture, the sprite id map (which ids are which, and where
their job and model live), the alignment rules, the test tools and the pitfalls. Do not rediscover them.

## Quality first (THEMING.md section 0)
**QA is the most important part of this work.** Generating sprites is easy; quality comes from looking at them in the running
game, by people and by independent reviewers who didn't make them. Plan more time for it than for making sprites.

**Every round of work:**
1. **Check savegames** (section 0.2): saves that show exactly what changed (every industry in a grid, all 63 track combinations, a patch of
   deliberately disconnected track, a town per climate), with a README of tile coordinates. They load with any
   graphics, so build them while the sprites are still being made. Look at each save before handing it out.
2. **Author's check** in game: 1x 32bpp first, then 1x 8bpp and 4x, every replaced climate. Make sure the picture shows the thing.
3. **Independent review per branch**, from a clean clone, next to the last release and OpenGFX. Then fixes.
4. **Whole-set critic** after the merges, 1x first, OpenGFX at the same tiles. Then fixes, and again.
5. **Fact-check feedback** against sources before acting on it.

Nothing may look worse than the OpenGFX sprite it replaces; otherwise keep OpenGFX's. A base set appears in the game's own menu:
start at 0.x, don't rush a release, and say openly that it was made with AI help.

## Setup (once per machine)
- Python venv with NML 0.9+, Pillow and numpy: `python3 -m venv .venv && .venv/bin/pip install nml pillow numpy`.
- `grfid` and `grfcodec`: `apt install grfcodec`, or without root `apt-get download grfcodec && dpkg-deb -x grfcodec_*.deb x`
  and copy `x/usr/bin/*` into `~/.local/bin`.
- Blender 4.3 (blender.org build for GPU: `SGFX_GPU=OPTIX` or `CUDA`) and OpenTTD 16 for the in-game tests
  (`OTTD=/path/to/openttd`, default `~/.local/opt/openttd-16.0-linux-generic-amd64/openttd`).
- Put `.venv/bin` and `~/.local/bin` first on PATH for every build command.

## A new theme, in this order
1. **Rename the set** (docs/THEMING.md §3.1): new name, 4-letter shortname and GRF ids. Keep the GPL and the OpenGFX credits.
2. **Retune the three global knobs:** the GRADE in `scripts/nmlc_override.py`, `kit.grade()` in
   `tools/sgfx/kit.py`, and the light in `tools/sgfx/render.py`. Build and look in game.
   This restyles every remaining OpenGFX sprite at once.
3. **Restyle materials and colours in the model modules** (`tools/sgfx/models/*.py`), area by area, starting with town houses.
   Use emissive materials for neon. Copy a module rather than rewriting the geometry.
4. **Re-render:** `tools/sgfx/rebuild_all.sh --only AREA` while iterating, and the full `tools/sgfx/rebuild_all.sh` at the end
   (then `tools/sgfx/mono_build.sh` for monorail and maglev).
5. **Build:** `make -j8 bundle`. Check the "N … sprites replaced" lines and test in game with `tools/sgfx/ingame.sh`
   (giant shot, plus a 4x shot with a TILE argument). Look at the images, crop them, fix, and repeat.
6. **For big jobs, fan out agents** (section 10): one git worktree, one jobs module and one reserved block of extra-grf ids per area.
   After merging, run `palettize.py --pnml` and `climate_pnml.py`.

## Design rules (THEMING.md section 11)
Readable at 1x before detail at 4x. No bare geometry without a clue to what it is. Roofs by real material. No sphere trees or bushes.
Ground that repeats: low contrast, no motif. It must be obvious which track is connected. Future rail types look as if the theme's
own country had built them. What a base set can't do at all: section 12.

## Never
- Publish a first version as 1.0, or publish anything nobody has reviewed in game.
- Run `render.py` on painted ids (terrain, water, foundations): use their generators (see THEMING.md §1).
- Paint company colour (magenta) without `cc=True` on the job.
- Test with an old bundle folder: delete all `sovietgfx-*/` bundles first.
- Trust a build's exit code through a pipe or from the background: check that the grfs are new.
- Change a shared helper (`bld.crane`, `town._clip`, `treeplace`) without re-rendering and looking at everything that uses it.
- Repaint a ground tile without redoing everything that contains it, in this order: roads, track, tunnel portals with hoods, shores, plots, icons (section 6).
- Repaint any of that before the new ground looks right on a large flat area at 1x.
- Remove `GIMP :=` from Makefile.config, or push to the upstream OpenGFX remote.

## Before you ship (each one caught real bugs)
- `git status --short sprites/` is empty, and a **clean clone** builds. Then `rm -rf sovietgfx-*/ && make bundle`, and compare
  `md5sum sgfx1_base.grf` with the bundle's copy.
- Flicker: `flicker_ingame.sh` shows 0 differing pixels between partial and full redraws, at 1x and 4x, with trains, buses and planes moving.
- Black faces: `black_scan.py`. New model modules use `@site.apart`; foliage carries `open_cut` (section 4).
- Lanes: `roadshift.py` within 0.5 px in every direction; trains and ships via their shift tables.
- Junctions: `track_check.py` and `mono_check.py` over all 63 combinations, 0 covered rail pixels. Bridges and crossings: rails continue without a step.
- Tunnel portals: hood and ground match in every climate (`stale_ground.py` doesn't see the hoods).
- Thin snow next to roads, track and houses at 1x: no dark islands in white.
- `git ls-files qa` is empty.
- Signals: every slot's lamps face the train it protects, as OpenGFX's sprite for that slot (`signal_ingame.sh`).
- Water: calm and animating at every zoom level (`water_ingame.sh` + `water_diff.py`). Smoke starts at the chimney.
- Raw-magenta scan (section 5); no duplicate job ids; signs suit every object that shares the sprite.
- Read THEMING.md sections 6 (traps), 7 (release), 8 (bugs that only show in a running game) and 9 (never verified).
